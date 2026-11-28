import { useEffect } from "react";
import { Link } from "react-router-dom";
import { useGet } from "../api/useGet";
import { LoadError, Loading } from "../components/ui";
import { flattenCourses, percent } from "../format";

export function LearningPage() {
  const dashboard = useGet("/api/dashboard");
  useEffect(() => {
    document.title = "My Learning · Lumen";
  }, []);
  if (dashboard.loading && !dashboard.data) return <Loading label="Opening your courses" />;
  if (dashboard.error) return <LoadError message={dashboard.error} onRetry={dashboard.reload} />;
  const courses = flattenCourses(dashboard.data);
  return (
    <section>
      <p className="eyebrow">My Learning</p>
      <h1>Pick up where you left off</h1>
      <p className="lede">These are the courses your current level lets you open.</p>
      {courses.length === 0 ? (
        <div className="empty">
          <h2>No course is open yet</h2>
          <p>Enroll in Spanish or French. Novice is the first level you can study.</p>
          <Link className="btn btn-primary" to="/languages">
            Browse courses
          </Link>
        </div>
      ) : (
        <div className="stack">
          {courses.map((course) => (
            <article key={course.id} className="card">
              <header className="page-head">
                <div>
                  <p className="eyebrow">
                    {course.languageName} · {course.level}
                  </p>
                  <h2>{course.title}</h2>
                  <p className="muted">
                    {course.lessonsCompleted} of {course.lessonsTotal} lessons complete
                    {course.practiceAccuracy == null ? "" : ` · ${course.practiceAccuracy}% practice accuracy`}
                  </p>
                </div>
              </header>
              <div className="meter" aria-hidden="true">
                <span style={{ width: `${percent(course.lessonsCompleted, course.lessonsTotal)}%` }} />
              </div>
              <div className="actions">
                {course.continueLesson ? (
                  <Link className="btn btn-primary btn-continue" to={`/lessons/${course.continueLesson.id}`}>
                    Continue: {course.continueLesson.title}
                  </Link>
                ) : (
                  <Link className="btn btn-secondary" to={`/courses/${course.id}/progress`}>
                    Review progress
                  </Link>
                )}
                <Link className="btn btn-ghost" to={`/courses/${course.id}`}>
                  Course outline
                </Link>
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
