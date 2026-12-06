import { useEffect, useReducer, useState } from 'react';
import { review, ping, usingStub } from './api.js';
import { initial, reducer } from './state.js';
import Header from './components/Header.jsx';
import RequestInput from './components/RequestInput.jsx';
import HighlightedText from './components/HighlightedText.jsx';
import ReviewPanel from './components/ReviewPanel.jsx';
import BriefEditor from './components/BriefEditor.jsx';
import ChecklistPanel from './components/ChecklistPanel.jsx';
import QuestionsPanel from './components/QuestionsPanel.jsx';
import { StatusBanner, ErrorBanner, Skeleton } from './components/Status.jsx';

function useTheme() {
  const [theme, setTheme] = useState(() => document.documentElement.dataset.theme || 'light');
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try { localStorage.setItem('theme', theme); } catch { /* private mode */ }
  }, [theme]);
  return [theme, () => setTheme((t) => (t === 'dark' ? 'light' : 'dark'))];
}

export default function App() {
  const [text, setText] = useState('');
  const [state, dispatch] = useReducer(reducer, initial);
  const [hoverId, setHoverId] = useState(null);
  const [theme, toggleTheme] = useTheme();

  useEffect(() => { ping(); }, []);

  async function submit() {
    if (state.phase === 'loading') return;
    dispatch({ type: 'submit' });
    setHoverId(null);
    try {
      dispatch({ type: 'success', data: await review(text.trim()) });
    } catch (e) {
      dispatch({ type: 'error', error: e.message });
    }
  }

  const { phase, data, error } = state;

  return (
    <div className="app">
      <Header theme={theme} onToggleTheme={toggleTheme} />
      <main>
        <RequestInput text={text} setText={setText} onSubmit={submit} loading={phase === 'loading'} />

        <div aria-live="polite" className="results">
          <StatusBanner phase={phase} stub={usingStub && phase === 'success'} />
          {phase === 'error' && <ErrorBanner message={error} onRetry={submit} />}
          {phase === 'loading' && <Skeleton />}

          {phase === 'success' && (
            <>
              <section className="two-col">
                <div className="panel">
                  <h2>Original request</h2>
                  <HighlightedText text={data.original_text} items={data.items}
                    hoverId={hoverId} setHoverId={setHoverId} />
                </div>
                <div className="panel">
                  <h2>Review</h2>
                  <ReviewPanel items={data.items} hoverId={hoverId} setHoverId={setHoverId} />
                </div>
              </section>
              <section className="two-col">
                <BriefEditor key={data.request_id} markdown={data.brief.markdown} />
                <ChecklistPanel checklist={data.checklist} />
              </section>
              <QuestionsPanel key={data.request_id + 'q'} questions={data.questions} />
            </>
          )}
        </div>
      </main>
    </div>
  );
}
