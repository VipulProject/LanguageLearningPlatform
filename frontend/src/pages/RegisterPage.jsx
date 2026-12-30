import { useEffect, useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { Icon } from "../components/Icons";
import { Banner, Field } from "../components/ui";
import { emailProblem, nameProblem, passwordProblem } from "../validation";

const EMPTY = { firstName: "", lastName: "", email: "", password: "" };

export function RegisterPage() {
  const { user, register } = useAuth();
  const navigate = useNavigate();
  const [values, setValues] = useState(EMPTY);
  const [fields, setFields] = useState({});
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    document.title = "Register · Lumen";
  }, []);

  if (user) return <Navigate to="/" replace />;

  function update(name, value) {
    setValues((current) => ({ ...current, [name]: value }));
  }

  async function onSubmit(event) {
    event.preventDefault();
    const next = {
      firstName: nameProblem(values.firstName, "first name"),
      lastName: nameProblem(values.lastName, "last name"),
      email: emailProblem(values.email),
      password: passwordProblem(values.password),
    };
    const active = Object.fromEntries(Object.entries(next).filter(([, message]) => message));
    setFields(active);
    if (Object.keys(active).length) return;
    setBusy(true);
    setError("");
    try {
      await register(values);
      navigate("/");
    } catch (err) {
      setError(err.message);
      setFields(err.fields || {});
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
        <h1>Create your studio</h1>
        <p className="tagline">A student account. Then Novice.</p>
        <p className="auth-help">Use a real email you can remember. The password needs 8 to 128 characters, with a letter and a number.</p>
        {error ? <Banner>{error}</Banner> : null}
        <Field id="firstName" label="First name" error={fields.firstName}>
          <input id="firstName" autoComplete="given-name" value={values.firstName} onChange={(event) => update("firstName", event.target.value)} />
        </Field>
        <Field id="lastName" label="Last name" error={fields.lastName}>
          <input id="lastName" autoComplete="family-name" value={values.lastName} onChange={(event) => update("lastName", event.target.value)} />
        </Field>
        <Field id="email" label="Email" error={fields.email}>
          <input id="email" type="email" autoComplete="email" value={values.email} onChange={(event) => update("email", event.target.value)} />
        </Field>
        <Field id="password" label="Password" error={fields.password}>
          <input
            id="password"
            type="password"
            autoComplete="new-password"
            value={values.password}
            onChange={(event) => update("password", event.target.value)}
          />
        </Field>
        <p className="hint">At least 8 characters, with a letter and a number.</p>
        <button className="btn btn-primary" type="submit" disabled={busy}>
          {busy ? "Creating your account" : "Create account"}
        </button>
        <p className="muted">
          Already registered? <Link to="/login">Sign in</Link>
        </p>
      </form>
    </section>
  );
}
