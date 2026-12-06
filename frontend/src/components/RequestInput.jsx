const MIN = 15;
const MAX = 4000;
const WARN = 3800;

const SAMPLES = [
  ['One-liner', 'Build a modern website quickly'],
  ['Gym app', 'I need a simple app for my gym. Can you do it ASAP?'],
  ['Detailed', 'We need a landing page with 5 sections: hero, features, pricing, testimonials, contact. We will supply content as a Google Doc. Deadline 20 Dec. Two rounds of revisions.'],
  ['Hinglish', 'hey bro need a thing for my college fest, something cool and professional'],
];

export default function RequestInput({ text, setText, onSubmit, loading }) {
  const n = text.length;
  const trimmed = text.trim().length;
  const tooShort = trimmed < MIN;
  const tooLong = n > MAX;
  const countClass = tooLong ? 'count danger' : n >= WARN ? 'count warn' : 'count';

  return (
    <section className="panel input-panel">
      <label htmlFor="request" className="field-label">Client’s message</label>
      <textarea id="request" value={text} rows={6} placeholder="Paste the client’s message here…"
        onChange={(e) => setText(e.target.value)}
        onKeyDown={(e) => { if ((e.ctrlKey || e.metaKey) && e.key === 'Enter' && !tooShort && !tooLong) onSubmit(); }} />
      <div className="input-row">
        <div className="chips" role="group" aria-label="Sample requests">
          <span className="muted">Samples:</span>
          {SAMPLES.map(([name, value]) => (
            <button key={name} type="button" className="chip" onClick={() => setText(value)}>{name}</button>
          ))}
        </div>
        <span className={countClass}>{n}/{MAX}</span>
      </div>
      <div className="actions">
        <span className="muted">{tooShort ? `At least ${MIN} characters needed` : tooLong ? 'Over the 4000 character limit' : 'Ctrl+Enter also works'}</span>
        <button type="button" className="btn primary" disabled={tooShort || tooLong || loading} onClick={onSubmit}>
          {loading ? 'Reviewing…' : 'Review request'}
        </button>
      </div>
    </section>
  );
}
