from dataclasses import dataclass
from typing import Any

import numpy as np

try:
    import cv2
except ModuleNotFoundError:
    cv2 = None


class CameraError(RuntimeError):
    """Raised when the local webcam cannot provide frames."""


@dataclass
class Webcam:
    """Small wrapper around OpenCV's stateful VideoCapture object.

    Keeping webcam access behind this class gives the FastAPI layer one place
    to open, read from, and release the physical camera safely.
    """

    camera_index: int = 0

    def __post_init__(self) -> None:
        self._capture: Any | None = None

    @property
    def is_open(self) -> bool:
        return self._capture is not None and self._capture.isOpened()

    def open(self) -> None:
        """Open the configured local webcam or raise a user-facing error."""
        if self.is_open:
            return

        if cv2 is None:
            raise CameraError("The 'opencv-python' package is required for webcam access.")

        capture = cv2.VideoCapture(self.camera_index)
        if not capture.isOpened():
            capture.release()
            raise CameraError(f"Could not open webcam with index {self.camera_index}.")

        self._capture = capture

    def read(self) -> np.ndarray:
        """Return one valid frame from the active webcam stream."""
        if not self.is_open or self._capture is None:
            raise CameraError("The webcam is not open.")

        ok, frame = self._capture.read()
        if not ok or frame is None or frame.size == 0:
            raise CameraError("The webcam did not return a valid frame.")

        return frame

    def release(self) -> None:
        """Release the webcam so other apps or future sessions can use it."""
        if self._capture is not None:
            self._capture.release()
            self._capture = None
