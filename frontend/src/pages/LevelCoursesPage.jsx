import { useEffect } from "react";
import { Link, useParams } from "react-router-dom";
import { useGet } from "../api/useGet";
import { BackLink, LoadError, Loading } from "../components/ui";

export function LevelCoursesPage() {
  const { languageId, level } = useParams();
  const { loading, error, data, reload } = useGet(`/api/languages/${languageId}/courses/${level}`);

  useEffect(() => {
    document.title = level ? `${level} · Lumen` : "Courses · Lumen";
  }, [level]);

  if (loading) return <Loading label="Opening courses" />;
  if (error) return <LoadError message={error} onRetry={reload} />;

  return (
    <section>
      <BackLink to={`/languages/${data.language.id}`}>Back to levels</BackLink>
      <p className="eyebrow">{data.language.name}</p>
      <h1>{data.level} courses</h1>
      <p className="page-guide">Open a course to see its chapters, continue a lesson, or check progress.</p>
      <div className="stack">
        {data.courses.map((course) => (
          <article key={course.id} className="card">
            <h2>{course.title}</h2>
            <p className="muted">
              {course.lessonsCompleted} of {course.lessonsTotal} lessons complete
            </p>
            <Link className="btn btn-primary" to={`/courses/${course.id}`}>
              Open course
            </Link>
          </article>
        ))}
      </div>
    </section>
  );
}
