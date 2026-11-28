import { useEffect } from "react";
import { Link, useParams } from "react-router-dom";
import { useGet } from "../api/useGet";
import { BackLink, LoadError, Loading } from "../components/ui";
import { flattenCourses, percent } from "../format";

export function AssessmentsPage() {
  const dashboard = useGet("/api/dashboard");
  useEffect(() => {
    document.title = "Assessments · Lumen";
  }, []);
  if (dashboard.loading && !dashboard.data) return <Loading label="Opening assessments" />;
  if (dashboard.error) return <LoadError message={dashboard.error} onRetry={dashboard.reload} />;
  const courses = flattenCourses(dashboard.data);
  return (
    <section>
      <p className="eyebrow">Assessments</p>
      <h1>Final module assessment</h1>
      <p className="lede">
        A scored assessment is what passes a level and opens the next one. That assessment is not open in this release, so these screens stay as a record of where you are.
      </p>
      {courses.length === 0 ? (
        <div className="empty">
          <h2>Enroll before an assessment</h2>
          <p>Open a language and start Novice. The assessment desk lists courses you can already study.</p>
          <Link className="btn btn-primary" to="/languages">
            Browse courses
          </Link>
        </div>
      ) : (
        <div className="stack">
          {courses.map((course) => (
            <article key={course.id} className="card">
              <p className="eyebrow">
                {course.languageName} · {course.level}
              </p>
              <h2>{course.title}</h2>
              <p className="muted">
                {course.lessonsCompleted} / {course.lessonsTotal} lessons complete · assessment not taken
              </p>
              <div className="actions">
                <Link className="btn btn-primary" to={`/courses/${course.id}/assessment`}>
                  Open assessment
                </Link>
                <Link className="btn btn-ghost" to={`/courses/${course.id}/results`}>
                  View record
                </Link>
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}

export function AssessmentPage() {
  const { courseId } = useParams();
  const { loading, error, data, reload } = useGet(courseId ? `/api/courses/${courseId}` : null);
  useEffect(() => {
    document.title = data?.title ? `Assessment · ${data.title}` : "Assessment · Lumen";
  }, [data]);
  if (loading) return <Loading label="Opening the assessment" />;
  if (error) return <LoadError message={error} onRetry={reload} />;
  const questionTotal = data.chapters.reduce(
    (sum, chapter) => sum + chapter.lessons.reduce((inner, lesson) => inner + lesson.questionCount, 0),
    0
  );
  return (
    <section>
      <BackLink to="/assessments">Back to assessments</BackLink>
      <article className="card">
        <span className="pill pill-wait">Not open yet</span>
        <h1 style={{ marginTop: 12 }}>Final assessment · {data.language.name} {data.level}</h1>
        <p className="lede">
          {data.title}. This check would be built from the lessons in the course. Scoring, a pass mark, and unlocking the next level are not available yet, so the start button stays off.
        </p>
        <div className="info-grid">
          <article className="stat-card">
            <strong>{questionTotal}</strong>
            <span>Practice questions in this course</span>
          </article>
          <article className="stat-card">
            <strong>{data.lessonsTotal}</strong>
            <span>Lessons to finish first</span>
          </article>
          <article className="stat-card">
            <strong>{data.lessonsCompleted}/{data.lessonsTotal}</strong>
            <span>Lessons already complete</span>
          </article>
        </div>
        <div className="actions" style={{ marginTop: 18 }}>
          <button className="btn btn-primary" type="button" disabled>
            Start assessment
          </button>
          <Link className="btn btn-ghost" to={`/courses/${data.id}/results`}>
            View record
          </Link>
          {data.continueLesson ? (
            <Link className="btn btn-secondary" to={`/lessons/${data.continueLesson.id}`}>
              Continue practicing
            </Link>
          ) : null}
        </div>
      </article>
    </section>
  );
}

export function ResultsPage() {
  const { courseId } = useParams();
  const { loading, error, data, reload } = useGet(courseId ? `/api/courses/${courseId}/progress` : null);
  useEffect(() => {
    document.title = data?.course?.title ? `Results · ${data.course.title}` : "Results · Lumen";
  }, [data]);
  if (loading) return <Loading label="Opening the record" />;
  if (error) return <LoadError message={error} onRetry={reload} />;
  const course = data.course;
  return (
    <section>
      <BackLink to={`/courses/${course.id}/assessment`}>Back to assessment</BackLink>
      <p className="eyebrow">
        {course.language.name} · {course.level}
      </p>
      <h1>Assessment results</h1>
      <div className="results-grid">
        <article className="card">
          <h2>Overall</h2>
          <p className="muted">No assessment has been taken, so there is no pass and the next level stays locked.</p>
          <p className="big-score">{course.practiceAccuracy == null ? "—" : `${course.practiceAccuracy}%`}</p>
          <p>Practice accuracy so far. This is not an assessment score.</p>
        </article>
        <article className="card">
          <h2>On record</h2>
          <ul className="skill-list">
            <li>
              <span>Lessons complete</span>
              <strong>
                {course.lessonsCompleted}/{course.lessonsTotal}
              </strong>
            </li>
            <li>
              <span>Correct answers</span>
              <strong>
                {course.correctAttempts}/{course.totalAttempts}
              </strong>
            </li>
            <li>
              <span>Course completion</span>
              <strong>{percent(course.lessonsCompleted, course.lessonsTotal)}%</strong>
            </li>
            <li>
              <span>Level pass</span>
              <strong>Not recorded</strong>
            </li>
          </ul>
          <div className="actions" style={{ marginTop: 16 }}>
            <Link className="btn btn-ghost" to={`/courses/${course.id}`}>
              Back to course
            </Link>
            {course.continueLesson ? (
              <Link className="btn btn-primary" to={`/lessons/${course.continueLesson.id}`}>
                Continue next lesson
              </Link>
            ) : null}
          </div>
        </article>
      </div>
    </section>
  );
}
