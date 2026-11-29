import { Navigate, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { RequireAuth } from "./components/RequireAuth";
import { ProfilePage, SettingsPage } from "./pages/AccountPages";
import { AdminPage } from "./pages/AdminPage";
import { AssessmentPage, AssessmentsPage, ResultsPage } from "./pages/AssessmentPages";
import { CoursePage } from "./pages/CoursePage";
import { HomePage } from "./pages/HomePage";
import { LanguagesPage } from "./pages/LanguagesPage";
import { LearningPage } from "./pages/LearningPage";
import { LessonPage } from "./pages/LessonPage";
import { LevelCoursesPage } from "./pages/LevelCoursesPage";
import { LevelsPage } from "./pages/LevelsPage";
import { LoginPage } from "./pages/LoginPage";
import { NotFoundPage } from "./pages/NotFoundPage";
import { PrepPage } from "./pages/PrepPage";
import { ProgressHomePage, ProgressPage } from "./pages/ProgressPage";
import { RegisterPage } from "./pages/RegisterPage";

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<HomePage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route
          path="/learning"
          element={
            <RequireAuth>
              <LearningPage />
            </RequireAuth>
          }
        />
        <Route
          path="/progress"
          element={
            <RequireAuth>
              <ProgressHomePage />
            </RequireAuth>
          }
        />
        <Route
          path="/assessments"
          element={
            <RequireAuth>
              <AssessmentsPage />
            </RequireAuth>
          }
        />
        <Route
          path="/prep"
          element={
            <RequireAuth>
              <PrepPage />
            </RequireAuth>
          }
        />
        <Route
          path="/profile"
          element={
            <RequireAuth>
              <ProfilePage />
            </RequireAuth>
          }
        />
        <Route
          path="/settings"
          element={
            <RequireAuth>
              <SettingsPage />
            </RequireAuth>
          }
        />
        <Route
          path="/languages"
          element={
            <RequireAuth>
              <LanguagesPage />
            </RequireAuth>
          }
        />
        <Route
          path="/languages/:languageId"
          element={
            <RequireAuth>
              <LevelsPage />
            </RequireAuth>
          }
        />
        <Route
          path="/languages/:languageId/:level"
          element={
            <RequireAuth>
              <LevelCoursesPage />
            </RequireAuth>
          }
        />
        <Route
          path="/courses/:courseId"
          element={
            <RequireAuth>
              <CoursePage />
            </RequireAuth>
          }
        />
        <Route
          path="/courses/:courseId/progress"
          element={
            <RequireAuth>
              <ProgressPage />
            </RequireAuth>
          }
        />
        <Route
          path="/courses/:courseId/assessment"
          element={
            <RequireAuth>
              <AssessmentPage />
            </RequireAuth>
          }
        />
        <Route
          path="/courses/:courseId/results"
          element={
            <RequireAuth>
              <ResultsPage />
            </RequireAuth>
          }
        />
        <Route
          path="/lessons/:lessonId"
          element={
            <RequireAuth>
              <LessonPage />
            </RequireAuth>
          }
        />
        <Route
          path="/admin"
          element={
            <RequireAuth role="Admin">
              <AdminPage />
            </RequireAuth>
          }
        />
        <Route path="/home" element={<Navigate to="/" replace />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}
