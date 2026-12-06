// The only file that talks to the backend.
// VITE_API_URL empty or unset = same origin (single deployment). Set it for local dev.
// VITE_USE_STUB=true serves the demo response below without any backend.
const BASE = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '');
export const usingStub = import.meta.env.VITE_USE_STUB === 'true';

const MESSAGES = {
  INPUT_TOO_SHORT: 'Paste at least 15 characters of the client’s message.',
  INPUT_TOO_LONG: 'That message is too long. The limit is 4000 characters.',
  RATE_LIMITED: 'Too many requests. Try again in a minute.',
  LLM_UNAVAILABLE: 'The AI service is busy, please retry.',
  INTERNAL: 'Something went wrong on our side. Please retry.',
  NETWORK: 'Could not reach the server. Check your connection and retry.',
};

export class ApiError extends Error {
  constructor(code) {
    super(MESSAGES[code] || MESSAGES.INTERNAL);
    this.code = code;
  }
}

export async function review(text) {
  if (usingStub) {
    await new Promise((r) => setTimeout(r, 700));
    return STUB;
  }
  let res;
  try {
    res = await fetch(`${BASE}/api/review`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ request_text: text }),
    });
  } catch {
    throw new ApiError('NETWORK');
  }
  const body = await res.json().catch(() => null);
  if (!res.ok) throw new ApiError(body?.error?.code || 'INTERNAL');
  return body;
}

// Wakes the free-tier server. Failure is fine and silent.
export function ping() {
  if (usingStub) return;
  fetch(`${BASE}/health`).catch(() => {});
}

const STUB = {
  request_id: 'r_stub',
  original_text: 'Build a modern website quickly',
  project_type: 'website',
  items: [
    { id: 'i1', category: 'vague_term', topic: 'design_style', status: 'unclear', label: 'Style not defined', quote: 'modern', start: 8, end: 14, reason: 'Subjective style word', source: 'lexicon' },
    { id: 'i2', category: 'deliverable', topic: 'deliverable_type', status: 'confirmed', label: 'A website', quote: 'website', start: 15, end: 22, reason: null, source: 'llm' },
    { id: 'i3', category: 'vague_term', topic: 'deadline', status: 'unclear', label: 'Deadline not defined', quote: 'quickly', start: 23, end: 30, reason: 'No date given', source: 'lexicon' },
    { id: 'm1', category: 'missing_decision', topic: 'scope_pages_screens', status: 'missing', label: 'Number and type of pages', quote: null, start: null, end: null, reason: 'Not stated', source: 'checklist' },
    { id: 'm2', category: 'missing_decision', topic: 'budget', status: 'missing', label: 'Budget', quote: null, start: null, end: null, reason: 'Not stated', source: 'checklist' },
  ],
  brief: { markdown: '# Project brief (draft)\n> Built only from details stated in the request. Items marked To be confirmed need the client’s answer.\n\n## Deliverables\n- A website — "website"\n\n## Features\n- To be confirmed\n\n## Constraints\n- To be confirmed\n\n## Timeline\n- To be confirmed\n\n## Responsibilities\n- To be confirmed\n\n## To be confirmed\n- Design style: To be confirmed (client wrote "modern")\n- Deadline: To be confirmed (client wrote "quickly")\n- Pages: To be confirmed\n- Budget: To be confirmed\n' },
  checklist: [
    { id: 'c1', text: 'A website', state: 'confirmed', item_ids: ['i2'] },
    { id: 'c2', text: 'Design style: To be confirmed', state: 'tbc', item_ids: ['i1'] },
    { id: 'c3', text: 'Deadline: To be confirmed', state: 'tbc', item_ids: ['i3'] },
    { id: 'c4', text: 'Pages: To be confirmed', state: 'tbc', item_ids: ['m1'] },
    { id: 'c5', text: 'Budget: To be confirmed', state: 'tbc', item_ids: ['m2'] },
  ],
  questions: [
    { id: 'q1', priority: 'high', topic: 'deadline', text: 'You wrote "quickly". What does that mean for this project? (Give a calendar date)', item_ids: ['i3'] },
    { id: 'q2', priority: 'high', topic: 'scope_pages_screens', text: 'How many pages or screens do you need, and which ones?', item_ids: ['m1'] },
    { id: 'q3', priority: 'medium', topic: 'design_style', text: 'You wrote "modern". What does that mean for this project? (Share 2 or 3 example sites you like)', item_ids: ['i1'] },
    { id: 'q4', priority: 'medium', topic: 'budget', text: 'What is your budget range for this project?', item_ids: ['m2'] },
  ],
  meta: { model: 'stub', latency_ms: 0, proposed: 0, rejected: 0, retries: 0 },
};