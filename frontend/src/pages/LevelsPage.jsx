import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import api from "../api/client";
import { useGet } from "../api/useGet";
import { Icon } from "../components/Icons";
import { BackLink, Banner, IconLock, LanguageMark, LoadError, Loading } from "../components/ui";
import { LEVEL_BLURB } from "../format";

const LEVEL_ICON = { Novice: "sprout", Intermediate: "progress", Expert: "star" };

export function LevelsPage() {
  const { languageId } = useParams();
  const { loading, error, data, reload } = useGet(`/api/languages/${languageId}/levels`);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");

  useEffect(() => {
    document.title = data?.language ? `${data.language.name} · Lumen` : "Levels · Lumen";
  }, [data]);

  if (loading) return <Loading label="Opening levels" />;
  if (error) return <LoadError message={error} onRetry={reload} />;

  async function enroll() {
    setBusy(true);
    setMessage("");
    try {
      await api.post(`/api/languages/${languageId}/enroll`);
      reload();
    } catch (err) {
      setMessage(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section>
      <BackLink to="/languages">Back to languages</BackLink>
      <div className="course-hero">
        <LanguageMark code={data.language.code} />
        <div>
          <p className="eyebrow">{data.language.name}</p>
          <h1>{data.enrolled ? "Choose your level to continue" : `Enroll in ${data.language.name}`}</h1>
          <p className="lede">
            {data.currentLevel
              ? `Your current level is ${data.currentLevel}. Passing a level with at least 3 stars opens the next one.`
              : "Novice is the entry level. Intermediate and Expert stay locked until the previous level is passed."}
          </p>
        </div>
      </div>
      {message ? <Banner>{message}</Banner> : null}
      {!data.enrolled ? (
        <button className="btn btn-primary" type="button" onClick={enroll} disabled={busy}>
          {busy ? "Enrolling" : `Enroll in ${data.language.name}`}
        </button>
      ) : null}
      <div className="level-grid" style={{ marginTop: 18 }}>
        {data.levels.map((level) => {
          const course = level.courses[0];
          const destination = level.unlocked && course?.id ? `/courses/${course.id}` : "";
          return (
            <article key={level.name} className={level.unlocked ? "level-card" : "level-card is-locked"}>
              <div className="level-icon" aria-hidden="true">
                {level.unlocked ? <Icon name={LEVEL_ICON[level.name] || "layers"} /> : <IconLock />}
              </div>
              <h2>{level.name}</h2>
              <p>{LEVEL_BLURB[level.name] || `${level.courseCount} courses`}</p>
              <p className="muted">
                {level.courseCount} {level.courseCount === 1 ? "course" : "courses"}
                {level.lockReason === "enroll" ? " · enroll to begin" : ""}
                {level.lockReason === "previous_level" ? " · unlocks when you pass the previous level" : ""}
              </p>
              {level.unlocked && destination ? (
                <Link className="btn btn-primary" to={destination}>
                  Select
                </Link>
              ) : (
                <button className="btn btn-ghost" type="button" disabled>
                  Select
                </button>
              )}
              {level.unlocked && level.courses.length > 1 ? (
                <Link to={`/languages/${languageId}/${level.name}`}>All {level.name} courses</Link>
              ) : null}
            </article>
          );
        })}
      </div>
    </section>
  );
}
