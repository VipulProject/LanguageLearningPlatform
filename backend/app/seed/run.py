"""Reset the local database and load the Phase 1 studio catalog."""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy import select, text
from werkzeug.security import generate_password_hash

from app.audit import reset_actor, set_actor
from app.config import STATIC_DIR
from app.constants import ROLE_ADMIN, ROLE_STUDENT
from app.db import Session, get_engine, init_engine, transaction
from app.models.base import Base
from app.models.identity import Role, User, UserRole
from app.models.learning import Chapter, Course, Language, Lesson, LessonMedia, PracticeQuestion
from app.repositories.users import UserRepository
from app.seed.catalog import LANGUAGES, validate_catalog
from app.seed.media_factory import MediaGenerationError, generate_catalog
from app.services.media_service import MediaError, MediaService
from app.validation import email_problem, normalize_email, password_problem


def reset_database() -> None:
    from flask import current_app

    init_engine(current_app.config["DATABASE_URL"])
    engine = get_engine()
    with engine.begin() as connection:
        connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
        Base.metadata.drop_all(bind=connection)
        Base.metadata.create_all(bind=connection)
        connection.exec_driver_sql("PRAGMA foreign_keys=ON")


def _publish(source: Path) -> None:
    media_root = STATIC_DIR / "media"
    if media_root.exists():
        shutil.rmtree(media_root)
    media_root.mkdir(parents=True)
    (media_root / ".gitkeep").write_text("", encoding="utf-8")
    for item in source.iterdir():
        dest = media_root / item.name
        if item.is_dir():
            shutil.copytree(item, dest)
        else:
            shutil.copy2(item, dest)


def _validate_media() -> None:
    service = MediaService(STATIC_DIR)
    for media in Session().scalars(select(LessonMedia)).all():
        service.validate_file(media.MediaUrl, media.MediaType)
    for question in Session().scalars(select(PracticeQuestion)).all():
        if question.MediaUrl:
            service.validate_file(question.MediaUrl)
        if question.SubtitlesUrl:
            path = service.path_for(question.SubtitlesUrl)
            if path.suffix.lower() != ".vtt" or not path.is_file():
                raise MediaError(f"Missing subtitles for {question.SubtitlesUrl}")


def _insert(built: dict, admin_email: str, admin_password: str) -> None:
    users = UserRepository()
    student = users.add(Role(Name=ROLE_STUDENT))
    admin_role = users.add(Role(Name=ROLE_ADMIN))
    admin = users.add(
        User(
            Email=admin_email,
            PasswordHash=generate_password_hash(admin_password),
            FirstName="Studio",
            LastName="Admin",
        )
    )
    users.add(UserRole(UserId=admin.Id, RoleId=admin_role.Id))
    actor = set_actor(admin.Id)
    try:
        clock = datetime(2026, 1, 1, 12, 0, 0)

        def tick() -> datetime:
            nonlocal clock
            clock += timedelta(seconds=1)
            return clock

        for language_data in LANGUAGES:
            language = users.add(Language(Code=language_data["code"], Name=language_data["name"], Created=tick()))
            for course_data in language_data["courses"]:
                course = users.add(
                    Course(LanguageId=language.Id, Title=course_data["title"], Level=course_data["level"], Created=tick())
                )
                for chapter_data in course_data["chapters"]:
                    chapter = users.add(Chapter(CourseId=course.Id, Title=chapter_data["title"], Created=tick()))
                    for sequence, lesson_data in enumerate(chapter_data["lessons"], start=1):
                        media_info = built[lesson_data["key"]]
                        lesson = users.add(
                            Lesson(
                                ChapterId=chapter.Id,
                                Title=lesson_data["title"],
                                SequenceOrder=sequence,
                                Created=tick(),
                            )
                        )
                        users.add(
                            LessonMedia(
                                LessonId=lesson.Id,
                                Title=lesson.Title,
                                MediaType=media_info["media_type"],
                                MediaUrl=media_info["media_url"],
                                DurationSeconds=media_info["duration_seconds"],
                                Transcripts={
                                    "objective": media_info["objective"],
                                    "subtitlesUrl": media_info["subtitles_url"],
                                    "cues": media_info["cues"],
                                },
                                Created=tick(),
                            )
                        )
                        for question in lesson_data["questions"]:
                            clip = media_info["clips"][question["clip"]]
                            users.add(
                                PracticeQuestion(
                                    LessonId=lesson.Id,
                                    QuestionType=question["type"],
                                    QuestionText=question["text"],
                                    Options=question.get("options"),
                                    ExpectedAnswer=question["answer"],
                                    DifficultyIndex=question["difficulty"],
                                    MediaUrl=media_info["media_url"],
                                    MediaStartOffset=clip["start"],
                                    MediaEndOffset=clip["end"],
                                    SubtitlesUrl=media_info["subtitles_url"],
                                    Created=tick(),
                                )
                            )
        _validate_media()
        _ = student
    finally:
        reset_actor(actor)


def main() -> int:
    from app import create_app

    app = create_app()
    with app.app_context():
        admin_email = normalize_email(os.environ.get("SEED_ADMIN_EMAIL", ""))
        admin_password = os.environ.get("SEED_ADMIN_PASSWORD", "")
        problems = []
        if email_problem(admin_email):
            problems.append("Set SEED_ADMIN_EMAIL in backend/.env to a real local address.")
        password_error = password_problem(admin_password)
        if password_error:
            if password_error.startswith("Choose"):
                problems.append(
                    "Set SEED_ADMIN_PASSWORD in backend/.env. Choose a real password before seeding or registering."
                )
            else:
                problems.append(
                    "Set SEED_ADMIN_PASSWORD in backend/.env. Use 8 to 128 characters with at least one letter and one number."
                )
        if problems:
            print("\n".join(problems))
            return 1
        try:
            validate_catalog()
            with tempfile.TemporaryDirectory(prefix="lumen-media-") as temp_dir:
                built, notes = generate_catalog(Path(temp_dir))
                for note in notes:
                    print(note)
                reset_database()
                _publish(Path(temp_dir))
                with transaction():
                    _insert(built, admin_email, admin_password)
        except (MediaGenerationError, MediaError, RuntimeError) as exc:
            print(f"Seed failed: {exc}")
            return 1
        with transaction():
            names = [
                name
                for name in Session().execute(text("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")).scalars()
                if not str(name).startswith("sqlite_")
            ]
            lessons = list(Session().scalars(select(Lesson)).all())
            questions = list(Session().scalars(select(PracticeQuestion)).all())
        print("Seed complete.")
        print(f"Admin email: {admin_email}")
        print("Admin password: the value of SEED_ADMIN_PASSWORD in backend/.env")
        print(f"Languages: {', '.join(language['name'] for language in LANGUAGES)}")
        print(f"Lessons: {len(lessons)}")
        print(f"Practice questions: {len(questions)}")
        print(f"Tables ({len(names)}): {', '.join(names)}")
        print(f"Database: {app.config['DATABASE_URL']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
