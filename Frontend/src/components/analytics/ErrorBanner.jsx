// src/components/analytics/ErrorBanner.jsx

export default function ErrorBanner({ message, onRetry }) {
  if (!message) return null;

  return (
    <div className="a-card a-error">
      <div className="a-error__title">Something went wrong</div>
      <div className="a-error__msg">{message}</div>
      {onRetry ? (
        <button className="a-btn a-btn--ghost" onClick={onRetry}>
          Retry
        </button>
      ) : null}
    </div>
  );
}
