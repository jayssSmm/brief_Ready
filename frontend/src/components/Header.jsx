export default function Header({ theme, onToggleTheme }) {
  const next = theme === 'dark' ? 'light' : 'dark';
  return (
    <header className="header">
      <div>
        <h1>BriefReady</h1>
        <p className="tagline">From vague request to clear brief</p>
      </div>
      <button type="button" className="btn ghost" onClick={onToggleTheme}
        aria-label={`Switch to ${next} mode`}>
        {theme === 'dark' ? '☀ Light mode' : '☾ Dark mode'}
      </button>
    </header>
  );
}
