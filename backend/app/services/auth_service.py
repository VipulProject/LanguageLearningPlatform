"""Registration and sign-in."""

from functools import lru_cache

from werkzeug.security import check_password_hash, generate_password_hash

from app.constants import ROLE_STUDENT
from app.db import transaction
from app.errors import AppError
from app.models.identity import User, UserRole
from app.repositories.users import UserRepository
from app.tokens import issue_token
from app.validation import clean_name, email_problem, name_problem, normalize_email, password_problem, validation_error


def user_payload(user: User, roles: list[str]) -> dict:
    return {
        "id": user.Id,
        "email": user.Email,
        "firstName": user.FirstName,
        "lastName": user.LastName,
        "roles": roles,
    }


@lru_cache(maxsize=1)
def _dummy_hash() -> str:
    return generate_password_hash("not-a-real-password")


class AuthService:
    def __init__(self, users: UserRepository | None = None):
        self.users = users or UserRepository()

    def register(self, payload: dict) -> tuple[dict, int]:
        fields = {}
        email_error = email_problem(payload.get("email"))
        password_error = password_problem(payload.get("password"))
        first_error = name_problem(payload.get("firstName"), "first name")
        last_error = name_problem(payload.get("lastName"), "last name")
        if email_error:
            fields["email"] = email_error
        if password_error:
            fields["password"] = password_error
        if first_error:
            fields["firstName"] = first_error
        if last_error:
            fields["lastName"] = last_error
        if fields:
            raise validation_error(fields)

        email = normalize_email(payload["email"])
        with transaction():
            if self.users.by_email(email):
                raise AppError("An account with this email already exists.", status=409, code="email_taken")
            role = self.users.role_by_name(ROLE_STUDENT)
            if role is None:
                raise AppError(
                    "The studio catalog is not ready yet. Run the seed script, then register.",
                    status=503,
                    code="not_ready",
                )
            user = self.users.add(
                User(
                    Email=email,
                    PasswordHash=generate_password_hash(payload["password"]),
                    FirstName=clean_name(payload["firstName"]),
                    LastName=clean_name(payload["lastName"]),
                )
            )
            self.users.add(UserRole(UserId=user.Id, RoleId=role.Id))
            body = {"token": issue_token(user.Id), "user": user_payload(user, [ROLE_STUDENT])}
        return body, 201

    def login(self, payload: dict) -> dict:
        email = normalize_email(payload.get("email"))
        password = payload.get("password")
        if email_problem(email) or not isinstance(password, str) or not password:
            raise AppError("The email or password is not right.", status=401, code="invalid_credentials")
        with transaction():
            user = self.users.by_email(email)
            password_ok = check_password_hash(user.PasswordHash if user else _dummy_hash(), password)
            if user is None or not password_ok:
                raise AppError("The email or password is not right.", status=401, code="invalid_credentials")
            roles = self.users.role_names(user.Id)
            return {"token": issue_token(user.Id), "user": user_payload(user, roles)}

    def me(self, user: User, roles: list[str]) -> dict:
        return user_payload(user, roles)
