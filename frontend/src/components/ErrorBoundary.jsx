import { Component } from "react";
import { Link } from "react-router-dom";

export class ErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { error: null };
  }

  static getDerivedStateFromError(error) {
    return { error };
  }

  render() {
    if (!this.state.error) return this.props.children;
    return (
      <div className="guest-shell">
        <main className="guest-main">
          <section className="trouble">
            <p className="eyebrow">Unexpected problem</p>
            <h1>The studio stumbled.</h1>
            <p className="lede">
              This page ran into a problem before it could finish. Your saved progress is still on this computer.
            </p>
            <div className="actions">
              <button className="btn btn-primary" type="button" onClick={() => window.location.assign("/")}>
                Reload the studio
              </button>
              <Link className="btn btn-ghost" to="/">
                Back to home
              </Link>
            </div>
          </section>
        </main>
        <footer className="guest-footer">Language Learning Platform · local studio. Progress stays on this computer.</footer>
      </div>
    );
  }
}
