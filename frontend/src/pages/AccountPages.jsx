import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import api from "../api/client";
import { useAuth } from "../auth/AuthContext";

export function ProfilePage() {
  const { user } = useAuth();
  useEffect(() => {
    document.title = "Profile · Lumen";
  }, []);
  return (
    <section>
      <p className="eyebrow">Profile</p>
      <h1>Your account</h1>
      <p className="lede">This is the name and email stored for your Lumen account on this computer.</p>
      <article className="card profile-card">
        <span className="avatar">{(user.firstName || "?").slice(0, 1)}</span>
        <div>
          <h2>
            {user.firstName} {user.lastName}
          </h2>
          <p className="muted">{user.email}</p>
          <div className="actions">
            {(user.roles || ["Student"]).map((role) => (
              <span key={role} className="pill">
                {role}
              </span>
            ))}
          </div>
        </div>
      </article>
      <p className="hint">
        Sign-in details and local notes live under <Link to="/settings">Settings</Link>.
      </p>
    </section>
  );
}

export function SettingsPage() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [future, setFuture] = useState({ tutor: null, mcp: null });
  useEffect(() => {
    document.title = "Settings · Lumen";
  }, []);
  useEffect(() => {
    let active = true;
    Promise.all([api.get("/api/future/tutor"), api.get("/api/future/mcp")])
      .then(([tutor, mcp]) => {
        if (!active) return;
        setFuture({ tutor: tutor.data, mcp: mcp.data });
      })
      .catch(() => {
        if (!active) return;
        setFuture({
          tutor: { active: false, message: "AI Tutor and Human Tutor stay off in this release." },
          mcp: { active: false, message: "MCP workflows stay off in this release." },
        });
      });
    return () => {
      active = false;
    };
  }, []);

  function signOut() {
    logout();
    navigate("/");
  }

  return (
    <section>
      <p className="eyebrow">Settings</p>
      <h1>This studio on your computer</h1>
      <p className="lede">These settings describe what Lumen keeps locally. Password change is not available in this release.</p>
      <article className="card">
        <h2>Session</h2>
        <p>
          Signed in as <strong>{user.email}</strong>. The session token stays in this browser until you sign out or it expires.
        </p>
        <button className="btn btn-primary" type="button" onClick={signOut}>
          Sign out
        </button>
      </article>
      <article className="card">
        <h2>What stays here</h2>
        <ul className="skill-list">
          <li>
            <span>Progress and practice</span>
            <strong>On this computer</strong>
          </li>
          <li>
            <span>Lesson notes</span>
            <strong>This browser</strong>
          </li>
          <li>
            <span>Password change</span>
            <strong>Not available</strong>
          </li>
          <li>
            <span>Tutor</span>
            <strong>{future.tutor?.active ? "On" : "Inactive"}</strong>
          </li>
          <li>
            <span>MCP</span>
            <strong>{future.mcp?.active ? "On" : "Inactive"}</strong>
          </li>
        </ul>
        <p className="hint">{future.tutor?.message}</p>
        <p className="hint">{future.mcp?.message}</p>
      </article>
    </section>
  );
}
