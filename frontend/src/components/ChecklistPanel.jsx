import { CopyButton } from './copy.jsx';

export default function ChecklistPanel({ checklist }) {
  const asText = () => checklist.map((c) => `- [${c.state === 'confirmed' ? 'x' : ' '}] ${c.text}`).join('\n');
  return (
    <div className="panel">
      <div className="panel-head">
        <h2>Checklist</h2>
        <CopyButton getText={asText} disabled={!checklist.length} />
      </div>
      {checklist.length === 0 && <p className="muted">No checklist items.</p>}
      <ul className="checklist">
        {checklist.map((c) => (
          <li key={c.id} className={c.state}>
            <span className="mark" aria-hidden="true">{c.state === 'confirmed' ? '✓' : '○'}</span>
            <span>{c.text}</span>
            <span className="sr-only">{c.state === 'confirmed' ? ' (confirmed)' : ' (to be confirmed)'}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
