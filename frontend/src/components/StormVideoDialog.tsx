import { useEffect, useRef, useState, type RefObject } from 'react';
import { Film, RotateCcw, X } from 'lucide-react';

const videoSource = '/videos/storm-hannes.mp4';

export default function StormVideoDialog({ onClose, returnFocusRef }: { onClose: () => void; returnFocusRef: RefObject<HTMLButtonElement | null> }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const video = useRef<HTMLVideoElement>(null);
  const closeTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const backdropPress = useRef(false);
  const [closing, setClosing] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const [state, setState] = useState<'checking' | 'ready' | 'missing' | 'failed'>('checking');

  useEffect(() => {
    const element = dialog.current;
    const previousFocus = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    element?.showModal();
    element?.focus();
    return () => {
      if (closeTimer.current) clearTimeout(closeTimer.current);
      element?.close();
      if (returnFocusRef.current?.isConnected) returnFocusRef.current.focus();
      else if (previousFocus?.isConnected) previousFocus.focus();
    };
  }, []);

  useEffect(() => {
    if (closing) return;
    const controller = new AbortController();
    setState('checking');
    // Vite may return index.html for a missing asset; status 200 alone is not a video.
    void fetch(videoSource, {
      method: 'HEAD', cache: 'no-store',
      signal: AbortSignal.any([controller.signal, AbortSignal.timeout(10000)]),
    }).then(response => {
      if (!controller.signal.aborted) setState(response.ok && /^video\//i.test(response.headers.get('Content-Type') ?? '') ? 'ready' : 'missing');
    }).catch(() => { if (!controller.signal.aborted) setState('failed'); });
    return () => controller.abort();
  }, [attempt, closing]);

  useEffect(() => {
    if (state !== 'ready') return;
    const player = video.current;
    return () => { player?.pause(); player?.removeAttribute('src'); player?.load(); };
  }, [state]);

  function close() {
    if (closing) return;
    video.current?.pause();
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) { onClose(); return; }
    setClosing(true);
    closeTimer.current = setTimeout(onClose, 180);
  }

  return <dialog ref={dialog} id="storm-hannes-film" tabIndex={-1} className={`storm-film-dialog ${closing ? 'is-closing' : ''}`}
    aria-labelledby="storm-film-title" aria-describedby="storm-film-description"
    onCancel={event => { event.preventDefault(); close(); }}
    onPointerDown={event => {
      const bounds = event.currentTarget.getBoundingClientRect();
      backdropPress.current = event.target === event.currentTarget && (event.clientX < bounds.left || event.clientX > bounds.right || event.clientY < bounds.top || event.clientY > bounds.bottom);
    }}
    onClick={event => {
      // Opening clicks and drags from the player must not dismiss the newly mounted dialog.
      if (!backdropPress.current || event.target !== event.currentTarget) return;
      backdropPress.current = false;
      const bounds = event.currentTarget.getBoundingClientRect();
      if (event.clientX < bounds.left || event.clientX > bounds.right || event.clientY < bounds.top || event.clientY > bounds.bottom) close();
    }}>
    <div className="storm-film-heading">
      <div><span className="eyebrow">THE REHEARSAL FILM</span><h2 id="storm-film-title">Storm Hannes</h2></div>
      <button className="icon-button" onClick={close} aria-label="Close Storm Hannes video"><X size={21} /></button>
    </div>
    <div className="storm-film-screen">
      {state === 'ready' ? <video ref={video} src={videoSource} controls autoPlay muted playsInline preload="metadata" aria-label="Storm Hannes rehearsal film" onError={() => setState('failed')} /> :
        <div className="storm-film-empty" role="status"><Film size={32} aria-hidden="true" /><p>{state === 'checking' ? 'Preparing the film…' : state === 'missing' ? 'The rehearsal film is coming soon.' : 'The film could not be played. Please try again.'}</p>{state !== 'checking' && <button className="text-button" onClick={() => setAttempt(value => value + 1)}><RotateCcw size={14} />Check again</button>}</div>}
    </div>
    <div className="storm-film-caption"><p id="storm-film-description">Rehearsal visualisation · not live monitoring. Film playback is separate from the selected study’s analytical results.</p>{state === 'ready' && <span>Starts muted · enable sound in the player</span>}</div>
  </dialog>;
}
