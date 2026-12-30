import { useEffect } from "react";
import { Link, useParams } from "react-router-dom";
import { useGet } from "../api/useGet";
import { BackLink, LanguageMark, LoadError, Loading } from "../components/ui";
import { percent } from "../format";

export function CoursePage() {
  const { courseId } = useParams();
  const { loading, error, data, reload } = useGet(courseId ? `/api/courses/${courseId}` : null);

  useEffect(() => {
    document.title = data?.title ? `${data.title} · Lumen` : "Course · Lumen";
  }, [data]);

  if (loading) return <Loading label="Opening the course" />;
  if (error) return <LoadError message={error} onRetry={reload} />;

  const doneWidth = percent(data.lessonsCompleted, data.lessonsTotal);

  return (
    <section>
      <BackLink to={`/languages/${data.language.id}`}>Back to levels</BackLink>
      <header className="page-head">
        <div className="course-hero">
          <LanguageMark code={data.language.code} />
          <div>
            <p className="eyebrow">
              {data.language.name} · {data.level}
            </p>
            <h1>{data.title}</h1>
            <p className="lede">
              {data.practiceAccuracy == null
                ? `${data.lessonsCompleted} / ${data.lessonsTotal} lessons complete. Practice a lesson to start your accuracy.`
                : `${data.lessonsCompleted} / ${data.lessonsTotal} lessons complete. Practice accuracy ${data.practiceAccuracy}%.`}
            </p>
          </div>
        </div>
        <div className="percent-block">
          <strong>{doneWidth}%</strong>
          <span>complete</span>
        </div>
      </header>
      <div className="meter" aria-label="Course completion">
        <span style={{ width: `${doneWidth}%` }} />
      </div>
      <p className="page-guide">
        Open a lesson from a chapter. A lesson is complete after you answer each practice question once and mark it complete. The final assessment stays closed until every lesson is done and your latest practice is at least 70%.
      </p>
      <div className="actions" style={{ marginTop: 14 }}>
        {data.continueLesson ? (
          <Link className="btn btn-primary" to={`/lessons/${data.continueLesson.id}`}>
            Continue
          </Link>
        ) : null}
        <Link className="btn btn-secondary" to={`/courses/${data.id}/progress`}>
          Progress
        </Link>
        <Link className="btn btn-ghost" to={`/courses/${data.id}/assessment`}>
          Assessment
        </Link>
      </div>
      <h2 className="section-title">Chapters</h2>
      {data.chapters.map((chapter, index) => {
        const done = chapter.lessons.filter((lesson) => lesson.isCompleted).length;
        const total = chapter.lessons.length;
        return (
          <article key={chapter.id} className="chapter-card">
            <div className="chapter-index">{index + 1}</div>
            <div>
              <h2>{chapter.title}</h2>
              <p className="muted">
                {done} / {total} {total === 1 ? "lesson" : "lessons"} complete
              </p>
              <div className="meter" aria-hidden="true">
                <span style={{ width: `${percent(done, total)}%` }} />
              </div>
              <ol className="lesson-list">
                {chapter.lessons.map((lesson) => (
                  <li key={lesson.id}>
                    <div>
                      <Link to={`/lessons/${lesson.id}`}>{lesson.title}</Link>
                      {lesson.objective ? <p className="muted">{lesson.objective}</p> : null}
                    </div>
                    <span className={lesson.isCompleted ? "pill pill-ok" : "pill"}>
                      {lesson.isCompleted ? "Complete" : `${lesson.attemptedCount}/${lesson.questionCount} practiced`}
                    </span>
                  </li>
                ))}
              </ol>
            </div>
          </article>
        );
      })}
    </section>
  );
}
