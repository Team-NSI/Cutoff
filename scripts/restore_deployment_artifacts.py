"""Explicit local bundle import on a provisioned Render disk; never downloads data."""
import argparse
import hashlib
import json
import os
from pathlib import Path,PurePosixPath
import tarfile


def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()


def restore(archive,expected,root):
    archive=Path(archive);root=Path(root).resolve()
    if digest(archive)!=expected:raise ValueError('Archive checksum mismatch')
    with tarfile.open(archive,'r:gz') as tf:
        members=tf.getmembers();names=[m.name for m in members]
        if len(names)!=len(set(names)) or len(names)>10000 or sum(m.size for m in members)>2_000_000_000:
            raise ValueError('Unexpected archive size or duplicate members')
        for member in members:
            p=PurePosixPath(member.name)
            if not member.isfile() or p.is_absolute() or '..' in p.parts or '\\' in member.name:
                raise ValueError('Unsafe archive member')
        manifest=json.load(tf.extractfile('HANDOVER_BUNDLE_MANIFEST.json'))
        records=manifest['files']
        if set(names)!={r['path'] for r in records}|{'HANDOVER_BUNDLE_MANIFEST.json'}:
            raise ValueError('Bundle inventory mismatch')
        # Verify all incoming payloads and conflicts before making any changes.
        for r in records:
            name=r['path']
            if not (name.startswith(('data/raw/','data/processed/','data/results/')) or name in
                    {'data/manifest.json','docs/DATA_SOURCES.md','docs/GALILEO_OBSERVATIONS.md'}):
                raise ValueError('Unexpected bundle path')
            target=root/name
            if not target.resolve().is_relative_to(root) or any(p.is_symlink() for p in [target,*target.parents]):
                raise ValueError('Bundle destination traverses a symlink')
            info=tf.getmember(name)
            if info.size!=r['size_bytes']:raise ValueError('Bundle size mismatch')
            if hashlib.sha256(tf.extractfile(info).read()).hexdigest()!=r['sha256']:
                raise ValueError('Payload checksum mismatch')
            if target.exists() and (not target.is_file() or digest(target)!=r['sha256']):
                raise ValueError('Conflicting existing file: '+name)
        for r in records:
            target=root/r['path'];target.parent.mkdir(parents=True,exist_ok=True)
            if not target.exists():
                with target.open('xb') as f:f.write(tf.extractfile(r['path']).read())
            os.utime(target,ns=(r['mtime_ns'],r['mtime_ns']))
            if target.stat().st_mtime_ns!=r['mtime_ns'] or digest(target)!=r['sha256']:
                raise ValueError('Restored fingerprint mismatch')
    return len(records)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive',type=Path)
    parser.add_argument('--sha256',required=True)
    parser.add_argument('--root',type=Path,default=Path('/app'))
    args=parser.parse_args()
    count=restore(args.archive,args.sha256,args.root)
    print(f'Verified/restored {count} files. Run scripts.validate_backend_artifacts before activating the API.')


if __name__=='__main__':main()
