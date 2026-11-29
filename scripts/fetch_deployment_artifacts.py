"""Restore an operator-configured HTTPS bundle; never acquire new satellite data."""
import hashlib
import re
import tempfile
import time
from pathlib import Path
from urllib.parse import urlsplit

import requests

from scripts.restore_deployment_artifacts import restore

MAX_ARCHIVE_BYTES = 128 * 1024 * 1024
DOWNLOAD_SECONDS = 300


def fetch_and_restore(url, expected, root):
    """Do not log URLs: private signed links can contain credentials."""
    try:
        parsed = urlsplit(url)
        valid_url = (parsed.scheme == 'https' and parsed.hostname and
                     not parsed.username and not parsed.password and not parsed.fragment)
    except ValueError:
        valid_url = False
    if not valid_url:
        raise ValueError('Artifact URL must be a direct HTTPS link without userinfo or fragment')
    if not re.fullmatch(r'[0-9a-fA-F]{64}', expected or ''):
        raise ValueError('CUTOFF_ARTIFACT_SHA256 must contain exactly 64 hexadecimal characters')
    expected = expected.lower()
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix='cutoff-artifacts-') as temporary:
        archive = Path(temporary) / 'bundle.tar.gz'
        checksum = hashlib.sha256()
        received = 0
        try:
            with requests.Session() as session:
                # No implicit .netrc credentials, proxies or retry policy.
                session.trust_env = False
                with session.get(url, stream=True, allow_redirects=False,
                                 timeout=(10, 30)) as response:
                    if response.status_code != 200:
                        raise ValueError('Artifact download requires HTTP 200; check the private direct link')
                    length = response.headers.get('Content-Length')
                    if length is not None and (not length.isdecimal() or int(length) > MAX_ARCHIVE_BYTES):
                        raise ValueError('Artifact download exceeds the permitted size or has invalid length')
                    with archive.open('xb') as output:
                        for chunk in response.iter_content(chunk_size=1024 * 1024):
                            if time.monotonic() - started > DOWNLOAD_SECONDS:
                                raise ValueError('Artifact download exceeded its time limit')
                            received += len(chunk)
                            if received > MAX_ARCHIVE_BYTES:
                                raise ValueError('Artifact download exceeds the permitted size')
                            checksum.update(chunk)
                            output.write(chunk)
        except requests.RequestException:
            # Requests exception text and response bodies can expose signed URLs.
            raise ValueError('Artifact download failed; check connectivity and private-link validity') from None
        if checksum.hexdigest() != expected:
            raise ValueError('Downloaded artifact checksum mismatch; nothing was restored')
        return restore(archive, expected, root)
