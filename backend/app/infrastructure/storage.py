"""Path-safe local storage manager."""

import hashlib
from pathlib import Path
from typing import Dict

from backend.app.core.config import Settings
from backend.app.core.exceptions import AquaPlanError


class StorageManager:
    """Manages local storage subdirectories and blocks path traversal."""

    def __init__(self, settings: Settings) -> None:
        self.root = settings.storage_root.resolve()
        self.buckets: Dict[str, Path] = {
            "db": settings.db_dir.resolve(),
            "uploads": settings.uploads_dir.resolve(),
            "reports": settings.reports_dir.resolve(),
            "logs": settings.logs_dir.resolve(),
        }

    def ensure_directories(self) -> None:
        """Create required local storage directories if missing."""
        self.root.mkdir(parents=True, exist_ok=True)
        for directory in self.buckets.values():
            directory.mkdir(parents=True, exist_ok=True)

    def resolve_safe_path(self, bucket: str, relative_path: str) -> Path:
        """Resolve a child file path inside a storage bucket safely."""
        if bucket not in self.buckets:
            raise AquaPlanError(
                code="INVALID_BUCKET",
                message_key="errors.invalid_storage_bucket",
                detail=f"Unknown storage bucket '{bucket}'.",
                status_code=400,
            )

        base_dir = self.buckets[bucket]
        target = (base_dir / relative_path).resolve()

        if not target.is_relative_to(base_dir) or target == base_dir:
            raise AquaPlanError(
                code="PATH_TRAVERSAL_BLOCKED",
                message_key="errors.path_traversal_blocked",
                detail="Access outside designated storage directory is forbidden.",
                status_code=400,
            )
        return target

    def check_health(self) -> Dict[str, Dict[str, bool]]:
        """Check availability and writability of storage buckets without exposing host paths."""
        report: Dict[str, Dict[str, bool]] = {}
        for name, directory in self.buckets.items():
            available = directory.is_dir()
            writable = False
            if available:
                probe = directory / ".health_probe"
                try:
                    probe.write_text("ok", encoding="utf-8")
                    probe.unlink()
                    writable = True
                except OSError:
                    writable = False
            report[name] = {"available": available, "writable": writable}
        return report

    @staticmethod
    def sha256_file(path: Path) -> str:
        """Compute SHA-256 digest of a local file."""
        hasher = hashlib.sha256()
        with path.open("rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                hasher.update(chunk)
        return hasher.hexdigest()