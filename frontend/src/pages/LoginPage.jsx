import { useEffect, useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import api from "../api/client";
import { useAuth } from "../auth/AuthContext";
import { Icon } from "../components/Icons";
import { Banner, Field } from "../components/ui";
import { emailProblem } from "../validation";

export function LoginPage() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [apiUp, setApiUp] = useState(true);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    document.title = "Sign in · Lumen";
    let active = true;
    api
      .get("/api/health")
      .then(() => {
        if (active) setApiUp(true);
      })
      .catch(() => {
        if (active) setApiUp(false);
      });
    return () => {
      active = false;
    };
  }, []);

  if (user) return <Navigate to="/" replace />;

  async function onSubmit(event) {
    event.preventDefault();
    const emailError = emailProblem(email);
    if (emailError || !password) {
      setError(emailError || "Enter the password for this account.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      await login(email, password);
      navigate("/");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="auth-stage">
      <form className="auth-card" onSubmit={onSubmit} noValidate>
        <div className="auth-mark" aria-hidden="true">
          <Icon name="cap" />
        </div>
        <h1>Language Learning Platform</h1>
        <p className="tagline">Learn · Practice · Progress</p>
        <p className="auth-help">Sign in with the email and password for your Lumen account. Progress stays on this computer.</p>
        {!apiUp ? <Banner>The studio API is not running. Start the backend, then refresh this page.</Banner> : null}
        {error ? <Banner>{error}</Banner> : null}
        <Field id="email" label="Email">
          <input id="email" type="email" autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} required />
        </Field>
        <Field id="password" label="Password">
          <input
            id="password"
            type="password"
            autoComplete="current-password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            required
          />
        </Field>
        <button className="btn btn-primary" type="submit" disabled={busy}>
          {busy ? "Signing in" : "Sign in"}
        </button>
        <p className="muted">
          New here? <Link to="/register">Create an account</Link>
        </p>
      </form>
    </section>
  );
}
