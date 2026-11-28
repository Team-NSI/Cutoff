import { useEffect, useId, useRef, useState } from 'react';
import { ChevronDown, ShieldAlert, X } from 'lucide-react';
import type { AreaNotice } from '../geospatial/areaNotices';
import AreaNotifications from './AreaNotifications';

export default function VulnerableAreasMenu({ notices, scope, preview, onFocus, onDetails }: {
  notices: AreaNotice[]; scope: string; preview: boolean; onFocus: (notice: AreaNotice) => void; onDetails: () => void;
}) {
  const [open, setOpen] = useState(false);
  const root = useRef<HTMLDivElement>(null), trigger = useRef<HTMLButtonElement>(null);
  const id = useId();
  useEffect(() => { setOpen(false); }, [scope]);
  useEffect(() => {
    if (!open) return;
    const outside = (event: PointerEvent) => { if (!root.current?.contains(event.target as Node)) setOpen(false); };
    const escape = (event: KeyboardEvent) => { if (event.key === 'Escape') { setOpen(false); trigger.current?.focus(); } };
    document.addEventListener('pointerdown', outside); document.addEventListener('keydown', escape);
    return () => { document.removeEventListener('pointerdown', outside); document.removeEventListener('keydown', escape); };
  }, [open]);
  return <div className="vulnerable-areas-menu" ref={root}>
    <button ref={trigger} className="vulnerability-trigger" aria-label={`Vulnerable areas${notices.length ? ` · ${notices.length} mapped findings` : ''}`} aria-haspopup="dialog" aria-controls={id} aria-expanded={open} onClick={() => setOpen(value => !value)}><ShieldAlert size={16} /><span>Vulnerable areas</span>{notices.length > 0 && <b className="area-notice-count">{notices.length}</b>}<ChevronDown className="area-menu-chevron" size={12} /></button>
    {open && <section id={id} role="dialog" aria-label="Vulnerable areas notifications" className="area-menu-dropdown panel">
      <div className="panel-heading"><h2>Vulnerable areas</h2><button className="icon-button" aria-label="Close vulnerable areas" onClick={() => { setOpen(false); trigger.current?.focus(); }}><X size={16} /></button></div>
      <p className="area-menu-context">{preview ? 'Exercise findings · simulated conditions' : 'Findings from the selected historical assessment'}</p>
      {notices.length ? <AreaNotifications notices={notices} onFocus={notice => { onFocus(notice); setOpen(false); trigger.current?.focus(); }} /> : <p className="muted-note">No mapped findings are available for this selection. Missing data is not an all-clear.</p>}
      <button className="area-menu-details text-button" onClick={() => { onDetails(); setOpen(false); }}>Open detailed overview →</button>
    </section>}
  </div>;
}
