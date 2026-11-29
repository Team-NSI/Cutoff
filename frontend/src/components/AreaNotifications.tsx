import { LockKeyhole, MapPin, ShieldAlert, Zap } from 'lucide-react';
import type { AreaNotice } from '../geospatial/areaNotices';

export default function AreaNotifications({ notices, onFocus }: { notices: AreaNotice[]; onFocus: (notice: AreaNotice) => void }) {
  return <div className="area-notifications" aria-label="Mapped area findings">
    {notices.slice(0, 20).map(notice => <article className={`area-notification ${notice.kind}`} key={notice.id}>
      <div className="area-notification-icon">{notice.kind === 'power' ? <Zap size={17} /> : notice.kind === 'obstruction' ? <LockKeyhole size={17} /> : <ShieldAlert size={17} />}</div>
      <div><small>{notice.kind === 'power' ? 'POWER INTERRUPTION' : notice.kind === 'obstruction' ? 'SIMULATED ROAD RESTRICTION' : notice.simulated ? 'SCENARIO EMPHASIS' : 'HIGHER RELATIVE EXPOSURE'}</small><h4>{notice.title}</h4><p>{notice.kind === 'power' ? 'Selected power asset in this rehearsal.' : notice.kind === 'obstruction' ? 'Unavailable in this exercise. Actual road status is not established.' : notice.simulated ? 'An exercise assumption on real road geometry.' : 'Flagged by the selected historical assessment; not a predicted closure.'}</p><button className="text-button" onClick={() => onFocus(notice)}><MapPin size={13} /> View on map</button></div>
    </article>)}
    {notices.length > 20 && <p className="muted-note">Showing 20 of {notices.length} mapped findings. The enabled layers retain the loaded source geometry.</p>}
  </div>;
}
