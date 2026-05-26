from dataclasses import dataclass
import os
from pathlib import Path
import sys


def project_root() -> Path:
    """Find the app root in source mode, editable installs, or packaged EXE runs."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent

    current = Path(__file__).resolve()
    for parent in current.parents:
        if (parent / "known_faces").exists() or (parent / "pyproject.toml").exists():
            return parent
    return Path.cwd()


def default_known_faces_dir() -> Path:
    """Resolve the known-faces folder, allowing deployment-specific overrides."""
    configured_dir = os.getenv("KNOWN_FACES_DIR")
    if configured_dir:
        return Path(configured_dir).expanduser().resolve()
    return project_root() / "known_faces"


@dataclass(frozen=True)
class AppSettings:
    """Runtime defaults used by both the API layer and the recognition pipeline."""

    known_faces_dir: Path = default_known_faces_dir()
    camera_index: int = 0
    tolerance: float = 0.6
    detection_model: str = "hog"
    frame_thickness: int = 3
    font_thickness: int = 2
