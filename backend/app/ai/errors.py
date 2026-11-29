"""Failures while talking to a language model. Messages stay free of secrets."""


class LLMOutputError(Exception):
    """The provider returned something that is not usable JSON."""
