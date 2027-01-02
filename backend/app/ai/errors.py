"""Failures while talking to a language model. Messages stay free of secrets."""

MODEL_RETRY_MESSAGE = "The studio could not finish that request. Try again in a moment."
MODEL_TIMEOUT_MESSAGE = "That request took too long. Try again in a moment."
MODEL_BUSY_MESSAGE = "The studio is busy right now. Try again in a moment."
MODEL_UNAVAILABLE_MESSAGE = "Live answers are not available right now. Try again in a moment."

_KIND_MESSAGES = {
    "timeout": MODEL_TIMEOUT_MESSAGE,
    "rate_limit": MODEL_BUSY_MESSAGE,
    "network": MODEL_RETRY_MESSAGE,
    "invalid": MODEL_RETRY_MESSAGE,
    "unavailable": MODEL_UNAVAILABLE_MESSAGE,
}


class LLMOutputError(Exception):
    """The provider returned something that is not usable JSON."""

    def __init__(self, message: str = "invalid", *, kind: str = "invalid"):
        super().__init__(message)
        self.kind = kind if kind in _KIND_MESSAGES else "invalid"

    @property
    def user_message(self) -> str:
        return _KIND_MESSAGES[self.kind]
