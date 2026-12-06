// Offsets are UTF-16 code units, exactly what JavaScript's slice uses.
export function segments(text, items) {
  const cuts = new Set([0, text.length]);
  items.forEach((i) => { if (i.start != null) { cuts.add(i.start); cuts.add(i.end); } });
  const pts = [...cuts].sort((a, b) => a - b);
  return pts.slice(0, -1).map((s, k) => ({
    s, e: pts[k + 1],
    ids: items.filter((i) => i.start != null && i.start <= s && i.end >= pts[k + 1]).map((i) => i.id),
  }));
}

export default function HighlightedText({ text, items, hoverId, setHoverId }) {
  const located = items.filter((i) => i.start != null);
  const jump = (id) => document.getElementById(`card-${id}`)?.scrollIntoView({ block: 'center', behavior: 'smooth' });

  return (
    <p className="original">
      {segments(text, located).map((seg) => {
        const slice = text.slice(seg.s, seg.e);
        if (!seg.ids.length) return <span key={seg.s}>{slice}</span>;
        const hit = located.filter((i) => seg.ids.includes(i.id));
        const lead = hit.find((i) => i.status === 'unclear') || hit[0]; // Unclear wins the colour
        return (
          <mark key={seg.s} data-item={lead.id}
            className={`hl ${lead.status}${seg.ids.includes(hoverId) ? ' active' : ''}`}
            title={`${lead.status === 'confirmed' ? 'Confirmed' : 'Unclear'}: ${lead.label}`}
            onMouseEnter={() => setHoverId(lead.id)} onMouseLeave={() => setHoverId(null)}
            onClick={() => jump(lead.id)}>
            {slice}
          </mark>
        );
      })}
    </p>
  );
}
