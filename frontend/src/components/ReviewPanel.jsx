import { useState } from 'react';

const STATUS_LABEL = { confirmed: 'Confirmed', unclear: 'Unclear', missing: 'Missing' };
const FILTERS = ['all', 'confirmed', 'unclear', 'missing'];

function ItemCard({ item, active, setHoverId }) {
  const jump = () => document.querySelector(`[data-item="${item.id}"]`)
    ?.scrollIntoView({ block: 'center', behavior: 'smooth' });
  return (
    <li id={`card-${item.id}`}>
      <button type="button" className={`card ${item.status}${active ? ' active' : ''}`}
        onMouseEnter={() => setHoverId(item.id)} onMouseLeave={() => setHoverId(null)}
        onFocus={() => setHoverId(item.id)} onBlur={() => setHoverId(null)} onClick={jump}>
        <span className={`badge ${item.status}`}>{STATUS_LABEL[item.status]}</span>
        <span className="card-label">{item.label}</span>
        {item.quote && <span className="card-quote">“{item.quote}”</span>}
        {item.reason && <span className="card-reason">{item.reason}</span>}
      </button>
    </li>
  );
}

export default function ReviewPanel({ items, hoverId, setHoverId }) {
  const [filter, setFilter] = useState('all');
  const count = (f) => (f === 'all' ? items.length : items.filter((i) => i.status === f).length);
  const shown = filter === 'all' ? items : items.filter((i) => i.status === filter);

  return (
    <>
      <div className="chips" role="group" aria-label="Filter items">
        {FILTERS.map((f) => (
          <button key={f} type="button" aria-pressed={filter === f}
            className={`chip${filter === f ? ' on' : ''}`} onClick={() => setFilter(f)}>
            {f === 'all' ? 'All' : STATUS_LABEL[f]} {count(f)}
          </button>
        ))}
      </div>
      {shown.length === 0 && <p className="muted">Nothing in this group.</p>}
      <ul className="cards">
        {shown.map((i) => <ItemCard key={i.id} item={i} active={hoverId === i.id} setHoverId={setHoverId} />)}
      </ul>
    </>
  );
}
