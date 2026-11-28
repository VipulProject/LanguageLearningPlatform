import { Link } from "react-router-dom";

export function BackLink({ to, children }) {
  return (
    <Link className="back-link" to={to}>
      ← {children}
    </Link>
  );
}

export function LanguageMark({ code }) {
  const key = (code || "").toLowerCase();
  const bands = key === "fr" ? ["#3d5a80", "#f7f1e4", "#9d3a24"] : ["#9d3a24", "#e4c56a", "#9d3a24"];
  const label = (code || "?").slice(0, 2).toUpperCase();
  return (
    <span className="flag" aria-hidden="true">
      {bands.map((color, index) => (
        <span key={`${label}-${index}`} style={{ background: color }} />
      ))}
      <span className="flag-code">{label}</span>
    </span>
  );
}

export function LoadError({ title = "We could not open this page.", message, onRetry }) {
  return (
    <section className="trouble">
      <p className="eyebrow">Something needs a moment</p>
      <h1>{title}</h1>
      <p className="lede">{message || "The studio hit a problem. Try again, or return home."}</p>
      <div className="actions">
        {onRetry ? (
          <button className="btn btn-primary" type="button" onClick={onRetry}>
            Try again
          </button>
        ) : null}
        <Link className="btn btn-ghost" to="/">
          Back to home
        </Link>
      </div>
    </section>
  );
}

export function Loading({ label = "Loading" }) {
  return (
    <p className="status" role="status">
      {label}
    </p>
  );
}

export function Banner({ kind = "error", children }) {
  return (
    <div className={`banner banner-${kind}`} role={kind === "error" ? "alert" : "status"}>
      {children}
    </div>
  );
}

export function Field({ id, label, error, children }) {
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      {children}
      {error ? <p className="field-error">{error}</p> : null}
    </div>
  );
}

export function Crumbs({ items }) {
  return (
    <nav className="crumbs" aria-label="Breadcrumb">
      <ol>
        {items.map((item, index) => (
          <li key={`${item.label}-${index}`}>
            {item.to && index < items.length - 1 ? <Link to={item.to}>{item.label}</Link> : <span>{item.label}</span>}
          </li>
        ))}
      </ol>
    </nav>
  );
}

export function IconLock() {
  return (
    <svg className="lock" width="16" height="16" viewBox="0 0 16 16" aria-hidden="true">
      <rect x="3.2" y="7" width="9.6" height="6.5" rx="1.4" fill="currentColor" />
      <path d="M5.2 7V5.1a2.8 2.8 0 0 1 5.6 0V7" fill="none" stroke="currentColor" strokeWidth="1.6" />
    </svg>
  );
}
