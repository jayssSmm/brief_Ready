import { useState } from 'react';
import { CopyButton } from './copy.jsx';

export default function BriefEditor({ markdown }) {
  const [value, setValue] = useState(markdown);
  const edited = value !== markdown;
  return (
    <div className="panel">
      <div className="panel-head">
        <h2>Brief <span className={`tag${edited ? ' edited' : ''}`}>{edited ? 'Edited' : 'AI draft'}</span></h2>
        <div className="row">
          <button type="button" className="btn small" disabled={!edited} onClick={() => setValue(markdown)}>Reset</button>
          <CopyButton getText={() => value} />
        </div>
      </div>
      <label htmlFor="brief" className="sr-only">Project brief, editable</label>
      <textarea id="brief" className="brief" value={value} onChange={(e) => setValue(e.target.value)} rows={16} />
      <p className="muted small-text">Editing the brief never changes the original or the review.</p>
    </div>
  );
}
