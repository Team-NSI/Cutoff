export const responseRoles = ['Unassigned', 'Exercise coordinator', 'Municipal liaison', 'Road authority liaison', 'Utility operator liaison', 'Public information liaison'] as const;
export type ResponseRole = typeof responseRoles[number];
export type ActionStatus = 'planned' | 'in_progress' | 'complete';
export interface ResponseEntry { acknowledgedAt: string | null; role: ResponseRole; status: ActionStatus; note: string }
export interface ResponseEvent { incidentId: string; timestamp: string; message: string }
export interface ResponseState { entries: Record<string, ResponseEntry>; events: ResponseEvent[] }
export type ResponseInput = { id: string } & ({ type: 'acknowledge' } | { type: 'assign'; role: ResponseRole } | { type: 'note'; note: string } | { type: 'status'; status: ActionStatus });
export type ResponseCommand = ResponseInput & { at: string };
export const emptyResponseEntry = (): ResponseEntry => ({ acknowledgedAt: null, role: 'Unassigned', status: 'planned', note: '' });
export function updateResponse(state: ResponseState, knownIds: Set<string>, command: ResponseCommand): ResponseState {
  if (!knownIds.has(command.id) || !Number.isFinite(Date.parse(command.at))) return state;
  const entry = { ...(state.entries[command.id] ?? emptyResponseEntry()) };
  let message = '';
  if (command.type === 'acknowledge') { if (entry.acknowledgedAt) return state; entry.acknowledgedAt = command.at; message = 'Incident acknowledged in the exercise'; }
  if (command.type === 'assign') {
    if (!responseRoles.includes(command.role) || entry.role === command.role) return state;
    entry.role = command.role; if (entry.status === 'complete') entry.status = 'planned';
    message = `Response role: ${entry.role}`;
  }
  if (command.type === 'note') { const note = command.note.slice(0, 1500); if (note !== entry.note && entry.status === 'complete') { entry.status = 'in_progress'; message = 'Completion reopened after decision evidence changed'; } entry.note = note; }
  if (command.type === 'status') {
    if (!['planned', 'in_progress', 'complete'].includes(command.status) || command.status === entry.status) return state;
    if (command.status !== 'planned' && (!entry.acknowledgedAt || entry.role === 'Unassigned')) return state;
    if (command.status === 'complete' && entry.note.trim().length < 10) return state;
    entry.status = command.status; message = `Exercise action ${entry.status.replaceAll('_', ' ')}`;
  }
  return { entries: { ...state.entries, [command.id]: entry }, events: message ? [...state.events, { incidentId: command.id, timestamp: command.at, message }].slice(-200) : state.events };
}
