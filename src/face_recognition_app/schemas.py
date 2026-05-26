from dataclasses import dataclass, field
from pathlib import Path

import numpy as np


@dataclass(frozen=True)
class KnownFace:
    """One reference identity loaded from the local known_faces directory."""

    name: str
    encoding: np.ndarray
    source_path: Path


@dataclass(frozen=True)
class LoadWarning:
    """Non-fatal problem found while loading known-face images."""

    file_name: str
    message: str


@dataclass(frozen=True)
class KnownFacesStore:
    """Loaded face encodings plus warnings to show in the browser UI."""

    faces: list[KnownFace] = field(default_factory=list)
    warnings: list[LoadWarning] = field(default_factory=list)

    @property
    def names(self) -> list[str]:
        return [face.name for face in self.faces]

    @property
    def encodings(self) -> list[np.ndarray]:
        return [face.encoding for face in self.faces]


@dataclass(frozen=True)
class FaceResult:
    """Recognition result for one face detected in a video frame."""

    name: str
    distance: float | None
    top: int
    right: int
    bottom: int
    left: int


@dataclass(frozen=True)
class RecognitionResult:
    """All face-recognition results produced for one processed frame."""

    faces: list[FaceResult]
    has_known_faces: bool
