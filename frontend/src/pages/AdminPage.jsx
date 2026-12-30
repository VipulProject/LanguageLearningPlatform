import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api from "../api/client";
import { LoadError, Loading } from "../components/ui";

export function AdminPage() {
  const [state, setState] = useState({ loading: true, error: "", users: [], courses: [], lessons: [] });

  useEffect(() => {
    document.title = "Admin · Lumen";
    let active = true;
    Promise.all([api.get("/api/admin/users"), api.get("/api/admin/courses"), api.get("/api/admin/lessons")])
      .then(([users, courses, lessons]) => {
        if (!active) return;
        setState({
          loading: false,
          error: "",
          users: users.data.users,
          courses: courses.data.courses,
          lessons: lessons.data.lessons,
        });
      })
      .catch((error) => {
        if (active) setState({ loading: false, error: error.message, users: [], courses: [], lessons: [] });
      });
    return () => {
      active = false;
    };
  }, []);

  if (state.loading) return <Loading label="Opening the admin lists" />;
  if (state.error) return <LoadError message={state.error} onRetry={() => window.location.reload()} />;

  return (
    <section>
      <p className="eyebrow">Admin</p>
      <h1>Studio lists</h1>
      <p className="lede">
        Read-only lists for the catalog. Upload IELTS and TOEFL passages from{" "}
        <Link to="/prep">Exam prep</Link>.
      </p>
      <p className="page-guide">These tables show the people, courses, and lessons stored on this computer. They cannot be edited here.</p>
      <h2>People</h2>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Name</th>
              <th>Email</th>
              <th>Roles</th>
            </tr>
          </thead>
          <tbody>
            {state.users.map((person) => (
              <tr key={person.id}>
                <td>
                  {person.firstName} {person.lastName}
                </td>
                <td>{person.email}</td>
                <td>{person.roles.join(", ") || "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <h2>Courses</h2>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Language</th>
              <th>Level</th>
              <th>Title</th>
            </tr>
          </thead>
          <tbody>
            {state.courses.map((course) => (
              <tr key={course.id}>
                <td>{course.languageName}</td>
                <td>{course.level}</td>
                <td>{course.title}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <h2>Lessons</h2>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Course</th>
              <th>Chapter</th>
              <th>Lesson</th>
              <th>Order</th>
            </tr>
          </thead>
          <tbody>
            {state.lessons.map((lesson) => (
              <tr key={lesson.id}>
                <td>
                  {lesson.courseTitle} · {lesson.level}
                </td>
                <td>{lesson.chapterTitle}</td>
                <td>{lesson.title}</td>
                <td>{lesson.sequenceOrder}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
