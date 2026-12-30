import { Link } from "react-router-dom";
import { useEffect } from "react";

export function NotFoundPage() {
  useEffect(() => {
    document.title = "Not found · Lumen";
  }, []);
  return (
    <section className="trouble">
      <p className="eyebrow">Page not found</p>
      <h1>That page is not in the studio.</h1>
      <p className="lede">The address may be mistyped. Home, courses, exam prep, and progress are still in the sidebar after you sign in.</p>
      <div className="actions">
        <Link className="btn btn-primary" to="/">
          Back to home
        </Link>
        <Link className="btn btn-ghost" to="/languages">
          Browse languages
        </Link>
      </div>
    </section>
  );
}