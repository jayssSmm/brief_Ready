import { useState } from 'react';
import { CopyButton } from './copy.jsx';

const TOP = 8;
const PRIORITY_LABEL = { high: 'High', medium: 'Medium', low: 'Low' };

export default function QuestionsPanel({ questions }) {
  const [picked, setPicked] = useState(() => new Set(questions.map((q) => q.id)));
  const [showAll, setShowAll] = useState(false);
  const visible = showAll ? questions : questions.slice(0, TOP);
  const toggle = (id) => setPicked((s) => { const n = new Set(s); n.has(id) ? n.delete(id) : n.add(id); return n; });

  const asText = () => {
    const lines = questions.filter((q) => picked.has(q.id)).map((q, i) => `${i + 1}. ${q.text}`);
    return `Hi, thanks for sending the details.\n\nBefore I start, I need to confirm a few things:\n\n${lines.join('\n')}`;
  };

  return (
    <div className="panel">
      <div className="panel-head">
        <h2>Questions for the client <span className="muted small-text">in priority order</span></h2>
        <CopyButton label="Copy selected" getText={asText} disabled={picked.size === 0} />
      </div>
      {questions.length === 0 && <p className="muted">Nothing to ask. Every detail was stated clearly.</p>}
      <ol className="questions">
        {visible.map((q) => (
          <li key={q.id}>
            <label>
              <input type="checkbox" checked={picked.has(q.id)} onChange={() => toggle(q.id)} />
              <span className={`badge prio ${q.priority}`}>{PRIORITY_LABEL[q.priority]}</span>
              <span>{q.text}</span>
            </label>
          </li>
        ))}
      </ol>
      <div className="row between">
        <span className="muted small-text">{picked.size} of {questions.length} selected</span>
        {questions.length > TOP && (
          <button type="button" className="btn small" onClick={() => setShowAll((v) => !v)}>
            {showAll ? 'Fewer questions' : `More questions (${questions.length - TOP})`}
          </button>
        )}
      </div>
    </div>
  );
}
