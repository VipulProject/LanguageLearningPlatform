import { Link } from "react-router-dom";
import { useEffect, useState } from "react";
import { useGet } from "../api/useGet";
import { useAuth } from "../auth/AuthContext";
import { Icon } from "../components/Icons";
import { LanguageMark, LoadError, Loading } from "../components/ui";
import { flattenCourses } from "../format";

function useTitle(title) {
  useEffect(() => {
    document.title = title ? `${title} · Lumen` : "Lumen";
  }, [title]);
}

export function HomePage() {
  const { user, ready } = useAuth();
  if (!ready) return <Loading label="Opening your studio" />;
  if (!user) return <GuestHome />;
  return <StudioHome />;
}

function GuestHome() {
  useTitle("Welcome");
  return (
    <section className="auth-stage">
      <div className="auth-card">
        <div className="auth-mark" aria-hidden="true">
          <Icon name="cap" />
        </div>
        <p className="eyebrow">Lumen</p>
        <h1>Language Learning Platform</h1>
        <p className="tagline">Learn · Practice · Progress</p>
        <p className="welcome-copy">
          Listen to a lesson, then answer each practice question. Novice is the open level. The next level waits until you pass the one before it with at least 3 stars.
        </p>
        <div className="stack">
          <Link className="btn btn-primary" to="/register">
            Create an account
          </Link>
          <Link className="btn btn-secondary" to="/login">
            Sign in
          </Link>
        </div>
      </div>
    </section>
  );
}

function StudioHome() {
  useTitle("Home");
  const { user } = useAuth();
  const dashboard = useGet("/api/dashboard");
  const catalog = useGet("/api/languages");
  const assessments = useGet("/api/assessments");
  const [languageQuery, setLanguageQuery] = useState("");

  if (
    (dashboard.loading && !dashboard.data) ||
    (catalog.loading && !catalog.data) ||
    (assessments.loading && !assessments.data)
  ) {
    return <Loading label="Gathering your progress" />;
  }
  if (dashboard.error || catalog.error || assessments.error) {
    return (
      <LoadError
        message={dashboard.error || catalog.error || assessments.error}
        onRetry={() => {
          dashboard.reload();
          catalog.reload();
          assessments.reload();
        }}
      />
    );
  }

  const courses = flattenCourses(dashboard.data);
  const lessonsCompleted = courses.reduce((sum, course) => sum + course.lessonsCompleted, 0);
  const lessonsTotal = courses.reduce((sum, course) => sum + course.lessonsTotal, 0);
  const accuracies = courses.map((course) => course.practiceAccuracy).filter((value) => value != null);
  const accuracy = accuracies.length ? Math.round(accuracies.reduce((sum, value) => sum + value, 0) / accuracies.length) : null;
  const next = courses.find((course) => course.continueLesson);
  const languages = catalog.data.languages || [];
  const assessmentCourses = assessments.data.courses || [];
  const assessmentsTaken = assessmentCourses.filter((course) => course.result).length;
  const starValues = assessmentCourses.map((course) => course.result?.ratings?.overall).filter((value) => value != null);
  const averageStars = starValues.length
    ? (starValues.reduce((sum, value) => sum + Number(value), 0) / starValues.length).toFixed(1)
    : null;
  const query = languageQuery.trim().toLowerCase();
  const visibleLanguages = languages.filter((language) => {
    if (!query) return true;
    return language.name.toLowerCase().includes(query) || language.code.toLowerCase().includes(query);
  });

  return (
    <section>
      <header className="page-head">
        <div>
          <p className="eyebrow">Home</p>
          <h1>Welcome back, {user.firstName}.</h1>
          <p className="lede">Continue your language learning journey. Search a language, open a level, or pick up the next lesson.</p>
        </div>
      </header>
      {next ? (
        <article className="continue-card">
          <div>
            <p className="eyebrow">Continue</p>
            <h2>{next.continueLesson.title}</h2>
            <p className="muted">
              {next.languageName} · {next.level} · {next.title}
            </p>
          </div>
          <Link className="btn btn-primary btn-continue" to={`/lessons/${next.continueLesson.id}`}>
            Continue lesson
          </Link>
        </article>
      ) : (
        <article className="continue-card">
          <div>
            <p className="eyebrow">Start here</p>
            <h2>Choose Spanish or French</h2>
            <p className="muted">Novice is open after you enroll. Intermediate and Expert stay locked until the previous level is passed with at least 3 stars.</p>
          </div>
          <Link className="btn btn-primary btn-continue" to="/languages">
            Choose a language
          </Link>
        </article>
      )}

      <div className="section-head">
        <h2 className="section-title">Select a language to start</h2>
        <label className="lang-search">
          <span className="sr-only">Search languages</span>
          <Icon name="search" />
          <input
            type="search"
            value={languageQuery}
            placeholder="Search name or code"
            onChange={(event) => setLanguageQuery(event.target.value)}
          />
        </label>
      </div>
      {languages.length === 0 ? (
        <div className="empty">
          <h2>The catalog is empty</h2>
          <p>The language catalog has not been loaded on this computer yet. Ask an administrator to seed it, then refresh this page.</p>
        </div>
      ) : visibleLanguages.length === 0 ? (
        <div className="empty">
          <h2>No language matches</h2>
          <p>Nothing matches that search. Try a name, or a code such as FR or ES.</p>
        </div>
      ) : (
        <div className="lang-grid">
          {visibleLanguages.map((language) => (
            <Link key={language.id} className="lang-card" to={`/languages/${language.id}`}>
              <div className="lang-card-top">
                <LanguageMark code={language.code} />
                <span className="lang-chevron" aria-hidden="true">
                  ›
                </span>
              </div>
              <strong>{language.name}</strong>
              <span className="muted">{language.enrolled ? "Enrolled. Pick a level." : "Not enrolled yet"}</span>
            </Link>
          ))}
        </div>
      )}

      <h2 className="section-title">Your learning progress</h2>
      <div className="stat-grid">
        <article className="stat-card">
          <div className="stat-top">
            <strong>{courses.length}</strong>
            <span className="stat-badge teal" aria-hidden="true">
              <Icon name="layers" />
            </span>
          </div>
          <span>{courses.length === 1 ? "Active course" : "Active courses"}</span>
        </article>
        <article className="stat-card">
          <div className="stat-top">
            <strong>{lessonsCompleted}</strong>
            <span className="stat-badge good" aria-hidden="true">
              <Icon name="check" />
            </span>
          </div>
          <span>{lessonsCompleted === 1 ? "Lesson completed" : "Lessons completed"}</span>
        </article>
        <article className="stat-card">
          <div className="stat-top">
            <strong>{assessmentsTaken}</strong>
            <span className="stat-badge clay" aria-hidden="true">
              <Icon name="assess" />
            </span>
          </div>
          <span>{assessmentsTaken === 1 ? "Assessment taken" : "Assessments taken"}</span>
        </article>
        <article className="stat-card">
          <div className="stat-top">
            <strong>{averageStars == null ? (accuracy == null ? "—" : `${accuracy}%`) : averageStars}</strong>
            <span className="stat-badge teal" aria-hidden="true">
              <Icon name="star" />
            </span>
          </div>
          <span>{averageStars == null ? "Practice accuracy" : "Average rating"}</span>
        </article>
      </div>
      {courses.length > 0 ? (
        <p className="progress-note">
          You've completed {lessonsCompleted} of {lessonsTotal} open lessons.
          {accuracy == null ? "" : ` ${accuracy}% of submitted answers are correct.`}
          {assessmentsTaken === 0
            ? " A final assessment opens after every lesson is complete and your latest practice is at least 70%."
            : ` ${assessmentsTaken} ${assessmentsTaken === 1 ? "assessment has" : "assessments have"} a saved result.`}
        </p>
      ) : (
        <p className="progress-note">Enroll in Spanish or French to open Novice. Progress, practice accuracy, and assessments appear here after you start a course.</p>
      )}
    </section>
  );
}
