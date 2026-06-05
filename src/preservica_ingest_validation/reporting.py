def human_readable_bytes(size_bytes):
    if size_bytes is None:
        return None

    size = float(size_bytes)

    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if size < 1024 or unit == "TB":
            return f"{size:.2f} {unit}"

        size = size / 1024


def human_readable_seconds(seconds):
    if seconds is None:
        return None

    seconds = int(round(seconds))

    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    remaining_seconds = seconds % 60

    if hours:
        return f"{hours}h {minutes}m {remaining_seconds}s"

    if minutes:
        return f"{minutes}m {remaining_seconds}s"

    return f"{remaining_seconds}s"


def add_human_readable_size_fields(value):
    if isinstance(value, dict):
        updated = {}

        for key, item in value.items():
            updated[key] = add_human_readable_size_fields(item)

            if key.endswith("_bytes") and isinstance(item, int):
                updated[f"{key}_human"] = human_readable_bytes(item)

        return updated

    if isinstance(value, list):
        return [
            add_human_readable_size_fields(item)
            for item in value
        ]

    return value


class Timer:
    def __init__(self, label):
        self.label = label
        self.started_at = None
        self.finished_at = None

    def __enter__(self):
        from datetime import datetime, timezone

        self.started_at = datetime.now(timezone.utc)
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        from datetime import datetime, timezone

        self.finished_at = datetime.now(timezone.utc)

    @property
    def duration_seconds(self):
        if not self.started_at or not self.finished_at:
            return None

        return (self.finished_at - self.started_at).total_seconds()

    def summary(self):
        return {
            "label": self.label,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "finished_at": self.finished_at.isoformat() if self.finished_at else None,
            "duration_seconds": self.duration_seconds,
        }
    
  