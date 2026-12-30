import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { useEffect, useId, useState } from "react";
import { useAuth } from "../auth/AuthContext";
import { Icon } from "./Icons";
import { Loading } from "./ui";

const NAV = [
  { to: "/", label: "Home", icon: "home", match: (path) => path === "/" },
  { to: "/learning", label: "My Learning", icon: "book", match: (path) => path.startsWith("/learning") },
  {
    to: "/languages",
    label: "Courses",
    icon: "courses",
    match: (path) => path.startsWith("/languages") || path.startsWith("/lessons") || /^\/courses\/[^/]+$/.test(path),
  },
  { to: "/progress", label: "Progress", icon: "progress", match: (path) => path === "/progress" || path.endsWith("/progress") },
  {
    to: "/assessments",
    label: "Assessments",
    icon: "assess",
    match: (path) => path.startsWith("/assessments") || path.endsWith("/assessment") || path.endsWith("/results"),
  },
  { to: "/prep", label: "Exam prep", icon: "prep", match: (path) => path.startsWith("/prep") },
  { to: "/profile", label: "Profile", icon: "profile", match: (path) => path.startsWith("/profile") },
  { to: "/settings", label: "Settings", icon: "settings", match: (path) => path.startsWith("/settings") },
];

function Footer() {
  return <footer className="studio-footer">Language Learning Platform · local studio. Progress stays on this computer.</footer>;
}

function SideNav({ items, pathname, onNavigate, onSignOut, navId }) {
  return (
    <>
      <Link className="brand" to="/" onClick={onNavigate}>
        <span className="brand-mark">
          <Icon name="cap" />
        </span>
        <span className="brand-copy">
          <strong>Lumen</strong>
          <span>Language lessons</span>
        </span>
      </Link>
      <nav id={navId} className="side-nav" aria-label="Primary">
        {items.map((item) => (
          <Link
            key={item.to}
            to={item.to}
            className={item.match(pathname) ? "active" : undefined}
            aria-current={item.match(pathname) ? "page" : undefined}
            onClick={onNavigate}
          >
            <Icon name={item.icon} />
            {item.label}
          </Link>
        ))}
      </nav>
      <div className="side-foot">
        <button type="button" className="side-signout" onClick={onSignOut}>
          <Icon name="out" />
          Sign out
        </button>
      </div>
    </>
  );
}

export function Layout() {
  const { user, ready, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [menuOpen, setMenuOpen] = useState(false);
  const [isMobile, setIsMobile] = useState(false);
  const navId = useId();

  useEffect(() => {
    window.scrollTo(0, 0);
  }, [location.pathname]);

  useEffect(() => {
    setMenuOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    const media = window.matchMedia("(max-width: 767px)");
    const sync = () => {
      setIsMobile(media.matches);
      if (!media.matches) setMenuOpen(false);
    };
    sync();
    media.addEventListener("change", sync);
    return () => media.removeEventListener("change", sync);
  }, []);

  useEffect(() => {
    if (!menuOpen) return undefined;
    function onKey(event) {
      if (event.key === "Escape") setMenuOpen(false);
    }
    document.addEventListener("keydown", onKey);
    document.body.classList.add("nav-open");
    return () => {
      document.removeEventListener("keydown", onKey);
      document.body.classList.remove("nav-open");
    };
  }, [menuOpen]);

  function signOut() {
    setMenuOpen(false);
    logout();
    navigate("/");
  }

  if (!ready) {
    return (
      <div className="guest-shell">
        <main className="guest-main">
          <Loading label="Opening your studio" />
        </main>
        <Footer />
      </div>
    );
  }

  if (!user) {
    return (
      <div className="guest-shell">
        <a className="skip" href="#content">
          Skip to content
        </a>
        <header className="guest-top">
          <Link className="wordmark" to="/">
            <span className="brand-mark">
              <Icon name="cap" />
            </span>
            Lumen
          </Link>
          <nav className="guest-nav" aria-label="Account">
            <NavLink to="/login">Sign in</NavLink>
            <NavLink to="/register">Register</NavLink>
          </nav>
        </header>
        <main id="content" tabIndex={-1} className="guest-main">
          <Outlet />
        </main>
        <footer className="guest-footer">Language Learning Platform · local studio. Progress stays on this computer.</footer>
      </div>
    );
  }

  const items = user.roles?.includes("Admin")
    ? [...NAV, { to: "/admin", label: "Admin", icon: "admin", match: (path) => path.startsWith("/admin") }]
    : NAV;
  const drawerClosed = isMobile && !menuOpen;

  return (
    <div className={`studio${menuOpen ? " is-nav-open" : ""}`}>
      <a className="skip" href="#content">
        Skip to content
      </a>
      <button
        type="button"
        className="nav-backdrop"
        aria-label="Close menu"
        tabIndex={menuOpen ? 0 : -1}
        onClick={() => setMenuOpen(false)}
      />
      <aside className="sidebar" aria-hidden={drawerClosed ? true : undefined}>
        <SideNav items={items} pathname={location.pathname} onNavigate={() => setMenuOpen(false)} onSignOut={signOut} navId={navId} />
      </aside>
      <div className="studio-body">
        <header className="studio-top">
          <button
            type="button"
            className="menu-toggle"
            aria-expanded={menuOpen}
            aria-controls={navId}
            onClick={() => setMenuOpen((open) => !open)}
          >
            <Icon name={menuOpen ? "close" : "menu"} />
            <span className="sr-only">{menuOpen ? "Close menu" : "Open menu"}</span>
          </button>
          <Link className="mobile-brand" to="/">
            <span className="brand-mark">
              <Icon name="cap" />
            </span>
            <strong>Lumen</strong>
          </Link>
          <Link className="user-chip" to="/profile">
            <span className="avatar">{(user.firstName || "?").slice(0, 1)}</span>
            <span className="user-copy">
              {user.firstName} {user.lastName}
              <small>{user.email}</small>
            </span>
          </Link>
          <button type="button" className="btn btn-ghost top-signout" onClick={signOut}>
            Sign out
          </button>
        </header>
        <main id="content" tabIndex={-1} className="studio-content">
          <Outlet />
        </main>
        <Footer />
      </div>
    </div>
  );
}
