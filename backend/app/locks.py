"""Process locks so two tabs cannot start or score the same assessment at once."""

from __future__ import annotations

import threading
from contextlib import contextmanager

_guard = threading.Lock()
_locks: dict[str, threading.Lock] = {}


@contextmanager
def named_lock(key: str):
    with _guard:
        lock = _locks.setdefault(key, threading.Lock())
    lock.acquire()
    try:
        yield
    finally:
        lock.release()
