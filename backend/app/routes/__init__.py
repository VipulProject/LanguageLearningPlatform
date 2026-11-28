from app.routes.admin import AdminCourseResource, AdminLessonResource, AdminUserResource
from app.routes.auth import LoginResource, MeResource, RegisterResource
from app.routes.health import HealthResource
from app.routes.learning import (
    CourseProgressResource,
    CourseResource,
    DashboardResource,
    EnrollResource,
    LanguageLevelResource,
    LanguageListResource,
    LessonResource,
    LevelCourseResource,
)
from app.routes.practice import AttemptResource, CompleteLessonResource, LessonQuestionResource


def register_routes(api) -> None:
    api.add_resource(HealthResource, "/api/health")
    api.add_resource(RegisterResource, "/api/auth/register")
    api.add_resource(LoginResource, "/api/auth/login")
    api.add_resource(MeResource, "/api/auth/me")
    api.add_resource(DashboardResource, "/api/dashboard")
    api.add_resource(LanguageListResource, "/api/languages")
    api.add_resource(LanguageLevelResource, "/api/languages/<string:language_id>/levels")
    api.add_resource(EnrollResource, "/api/languages/<string:language_id>/enroll")
    api.add_resource(LevelCourseResource, "/api/languages/<string:language_id>/courses/<string:level>")
    api.add_resource(CourseResource, "/api/courses/<string:course_id>")
    api.add_resource(CourseProgressResource, "/api/courses/<string:course_id>/progress")
    api.add_resource(LessonResource, "/api/lessons/<string:lesson_id>")
    api.add_resource(LessonQuestionResource, "/api/lessons/<string:lesson_id>/questions")
    api.add_resource(CompleteLessonResource, "/api/lessons/<string:lesson_id>/complete")
    api.add_resource(AttemptResource, "/api/practice/attempts")
    api.add_resource(AdminUserResource, "/api/admin/users")
    api.add_resource(AdminCourseResource, "/api/admin/courses")
    api.add_resource(AdminLessonResource, "/api/admin/lessons")
