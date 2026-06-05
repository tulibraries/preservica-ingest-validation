import csv
import threading
from datetime import datetime, timezone
from pathlib import Path

from preservica_ingest_validation.reporting import human_readable_bytes


class TrackingUploadProgress:
    def __init__(self, filename, batch_id=None, sample_interval_seconds=5, verbose=True):
        self.filename = Path(filename)
        self.batch_id = batch_id
        self.size_bytes = self.filename.stat().st_size
        self.seen_so_far = 0
        self.started_at = datetime.now(timezone.utc)
        self.last_sample_at = self.started_at
        self.sample_interval_seconds = sample_interval_seconds
        self.samples = []
        self.lock = threading.Lock()
        self.verbose = verbose

    def __call__(self, value):
        with self.lock:
            if hasattr(value, "bytes_read"):
                current_bytes = int(value.bytes_read)
            elif isinstance(value, int):
                current_bytes = value
            else:
                return

            self.seen_so_far = min(current_bytes, self.size_bytes)

            now = datetime.now(timezone.utc)
            elapsed = (now - self.started_at).total_seconds()

            if elapsed <= 0:
                mb_per_second = None
            else:
                mb_per_second = (self.seen_so_far / (1024 * 1024)) / elapsed

            percent = (self.seen_so_far / self.size_bytes) * 100 if self.size_bytes else 0

            should_sample = (
                not self.samples
                or (now - self.last_sample_at).total_seconds() >= self.sample_interval_seconds
                or self.seen_so_far >= self.size_bytes
            )

            if should_sample:
                sample = {
                    "timestamp": now.isoformat(),
                    "batch_id": self.batch_id,
                    "filename": self.filename.name,
                    "seen_so_far": self.seen_so_far,
                    "seen_so_far_human": human_readable_bytes(self.seen_so_far),
                    "size_bytes": self.size_bytes,
                    "size_bytes_human": human_readable_bytes(self.size_bytes),
                    "percent": round(percent, 2),
                    "elapsed_seconds": round(elapsed, 3),
                    "mb_per_second": round(mb_per_second, 3) if mb_per_second is not None else None,
                }

                self.samples.append(sample)
                self.last_sample_at = now

                if self.verbose:
                    print(
                        f"{self.batch_id or ''} {self.filename.name}: "
                        f"{sample['percent']}% "
                        f"({sample['mb_per_second']} MB/s)"
                    )

    def summary(self):
        finished_at = datetime.now(timezone.utc)
        elapsed = (finished_at - self.started_at).total_seconds()

        if elapsed <= 0:
            average_mb_per_second = None
        else:
            average_mb_per_second = (self.seen_so_far / (1024 * 1024)) / elapsed

        return {
            "batch_id": self.batch_id,
            "filename": self.filename.name,
            "size_bytes": self.size_bytes,
            "size_bytes_human": human_readable_bytes(self.size_bytes),
            "bytes_transferred": self.seen_so_far,
            "bytes_transferred_human": human_readable_bytes(self.seen_so_far),
            "started_at": self.started_at.isoformat(),
            "finished_at": finished_at.isoformat(),
            "duration_seconds": elapsed,
            "average_mb_per_second": average_mb_per_second,
            "sample_count": len(self.samples),
            "samples": self.samples,
        }


def write_progress_samples_csv(samples, output_path):
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "timestamp",
        "batch_id",
        "filename",
        "seen_so_far",
        "seen_so_far_human",
        "size_bytes",
        "size_bytes_human",
        "percent",
        "elapsed_seconds",
        "mb_per_second",
    ]

    with output_path.open("w", encoding="utf-8", newline="") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(samples)

    return output_path