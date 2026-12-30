import { useEffect } from "react";
import { Link } from "react-router-dom";
import { useGet } from "../api/useGet";
import { LanguageMark, LoadError, Loading } from "../components/ui";

export function LanguagesPage() {
  const { loading, error, data, reload } = useGet("/api/languages");
  useEffect(() => {
    document.title = "Courses · Lumen";
  }, []);
  if (loading) return <Loading label="Looking up languages" />;
  if (error) return <LoadError message={error} onRetry={reload} />;
  const languages = data.languages || [];
  return (
    <section>
      <p className="eyebrow">Courses</p>
      <h1>Choose a language</h1>
      <p className="lede">Spanish and French each open at Novice. The next level stays locked until that Novice course is passed.</p>
      <p className="page-guide">Pick a language to see its levels. You enroll once, then study the courses that your current level lets you open.</p>
      {languages.length === 0 ? (
        <div className="empty">
          <h2>The catalog is empty</h2>
          <p>The language catalog has not been loaded on this computer yet. Ask an administrator to seed it, then refresh this page.</p>
        </div>
      ) : (
        <div className="lang-grid">
          {languages.map((language) => (
            <Link key={language.id} className="lang-card" to={`/languages/${language.id}`}>
              <div className="lang-card-top">
                <LanguageMark code={language.code} />
                <span className="lang-chevron" aria-hidden="true">
                  ›
                </span>
              </div>
              <strong>{language.name}</strong>
              <span className="muted">{language.code.toUpperCase()} · {language.enrolled ? "Choose a level" : "Enroll to begin"}</span>
            </Link>
          ))}
        </div>
      )}
    </section>
  );
}
