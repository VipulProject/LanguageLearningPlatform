import { useEffect } from "react";
import { Link, useParams } from "react-router-dom";
import { useGet } from "../api/useGet";
import { BackLink, LoadError, Loading } from "../components/ui";
import { flattenCourses, percent } from "../format";

export function ProgressHomePage() {
  const dashboard = useGet("/api/dashboard");
  useEffect(() => {
    document.title = "Progress · Lumen";
  }, []);
  if (dashboard.loading && !dashboard.data) return <Loading label="Adding up your practice" />;
  if (dashboard.error) return <LoadError message={dashboard.error} onRetry={dashboard.reload} />;
  const courses = flattenCourses(dashboard.data);
  if (courses.length === 1) return <ProgressPage courseId={courses[0].id} />;
  return (
    <section>
      <p className="eyebrow">Progress</p>
      <h1>Learning progress</h1>
      <p className="lede">Each open course has its own lesson count and practice accuracy. Open a course to see the full progress view.</p>
      {courses.length === 0 ? (
        <div className="empty">
          <h2>Nothing to track yet</h2>
          <p>Enroll in a language and open Novice. Your lesson count will show up here.</p>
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
                {course.lessonsCompleted} / {course.lessonsTotal} lessons complete
                {course.practiceAccuracy == null ? "" : ` · ${course.practiceAccuracy}% practice accuracy`}
              </p>
              <div className="meter" aria-hidden="true">
                <span style={{ width: `${percent(course.lessonsCompleted, course.lessonsTotal)}%` }} />
              </div>
              <Link className="btn btn-secondary" to={`/courses/${course.id}/progress`}>
                Open progress
              </Link>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}

export function ProgressPage({ courseId: forcedId }) {
  const params = useParams();
  const courseId = forcedId || params.courseId;
  const { loading, error, data, reload } = useGet(courseId ? `/api/courses/${courseId}/progress` : null);

  useEffect(() => {
    document.title = data?.course?.title ? `Progress · ${data.course.title}` : "Progress · Lumen";
  }, [data]);

  if (loading) return <Loading label="Adding up your practice" />;
  if (error) return <LoadError message={error} onRetry={reload} />;

  const course = data.course;
  const width = percent(course.lessonsCompleted, course.lessonsTotal);
  return (
    <section>
      <BackLink to={`/courses/${course.id}`}>Back to course</BackLink>
      <p className="eyebrow">
        {course.language.name} · {course.level}
      </p>
      <h1>Learning progress</h1>
      <p className="lede">
        Practice accuracy counts every answer you send.
        <br />
        A lesson is complete after you answer each practice question once and mark it complete.
      </p>
      <div className="progress-grid">
        <article className="card">
          <h2>Overall progress</h2>
          <div className="ring-wrap">
            <div className="ring" style={{ "--p": width }} aria-hidden="true">
              <span>{width}%</span>
            </div>
            <div>
              <p>
                <strong>
                  {course.lessonsCompleted} / {course.lessonsTotal}
                </strong>{" "}
                lessons completed
              </p>
              <p className="muted">{course.title}</p>
            </div>
          </div>
          <div className="meter" aria-label="Lesson completion">
            <span style={{ width: `${width}%` }} />
          </div>
        </article>
        <article className="card">
          <h2>Recent activity</h2>
          <ul className="activity-list">
            {data.lessons.map((lesson) => (
              <li key={lesson.id}>
                <div>
                  <Link to={`/lessons/${lesson.id}`}>{lesson.title}</Link>
                  <p className="muted">{lesson.chapterTitle}</p>
                </div>
                <span className={lesson.isCompleted ? "pill pill-ok" : "pill"}>
                  {lesson.isCompleted ? "Complete" : lesson.attemptedCount > 0 ? "In progress" : "Not started"}
                </span>
              </li>
            ))}
          </ul>
          <p className="hint">
            {course.practiceAccuracy == null
              ? "Practice accuracy starts after your first answer."
              : `Practice accuracy is ${course.practiceAccuracy}%.`}{" "}
            <span className="nowrap">
              {course.correctAttempts} of {course.totalAttempts} answers are correct.
            </span>{" "}
            The final test opens when every lesson is complete and your latest practice <span className="nowrap">is at least 70%</span>.
          </p>
          <div className="actions" style={{ marginTop: 16 }}>
            <Link className="btn btn-secondary" to={`/courses/${course.id}/assessment`}>
              Open assessment
            </Link>
          </div>
        </article>
      </div>
    </section>
  );
}
