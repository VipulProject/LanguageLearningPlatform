"""ISO timestamps for API payloads. Stored datetimes are naive UTC."""


def iso(value):
    if value is None:
        return None
    return value.isoformat(timespec="seconds") + "Z"
