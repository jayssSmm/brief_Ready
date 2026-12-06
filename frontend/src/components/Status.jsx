import { useEffect, useState } from 'react';

export function StatusBanner({ phase, stub }) {
  const [slow, setSlow] = useState(false);
  useEffect(() => {
    setSlow(false);
    if (phase !== 'loading') return undefined;
    const t = setTimeout(() => setSlow(true), 6000);
    return () => clearTimeout(t);
  }, [phase]);

  if (phase === 'loading' && slow) {
    return <p className="banner info" role="status">Waking the server (free tier). The first request can take up to a minute.</p>;
  }
  if (stub) {
    return <p className="banner info" role="status">Showing demo data. Turn off VITE_USE_STUB to review your own text.</p>;
  }
  return null;
}

export function ErrorBanner({ message, onRetry }) {
  return (
    <div className="banner error" role="alert">
      <span>{message}</span>
      <button type="button" className="btn small" onClick={onRetry}>Retry</button>
    </div>
  );
}

export function Skeleton() {
  return (
    <div className="skeleton" aria-hidden="true">
      <div className="panel"><i /><i /><i className="short" /></div>
      <div className="panel"><i /><i /><i /><i className="short" /></div>
    </div>
  );
}