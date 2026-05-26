from collections.abc import Generator
import os
from pathlib import Path
import sys
from threading import RLock
from threading import Timer
import time
import webbrowser

from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
import uvicorn

try:
    import cv2
except ModuleNotFoundError:
    cv2 = None

from face_recognition_app.camera import CameraError, Webcam
from face_recognition_app.config import AppSettings
from face_recognition_app.vision import (
    draw_recognition_result,
    load_known_faces,
    recognize_frame,
)


settings = AppSettings()
known_faces_store = load_known_faces(settings.known_faces_dir)
camera = Webcam(camera_index=settings.camera_index)

# A physical webcam is a single shared resource. The lock prevents Start, Stop,
# and the MJPEG generator from reading/releasing it at the same time.
camera_lock = RLock()
stream_state: dict[str, str | None] = {"error": None}


def bundled_web_dir() -> Path:
    """Resolve static UI files in both source-tree and PyInstaller builds."""
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS) / "face_recognition_app" / "web"
    return Path(__file__).resolve().parent / "web"


web_dir = bundled_web_dir()

app = FastAPI(title="Live Face Recognition")
app.mount("/static", StaticFiles(directory=web_dir), name="static")


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return (web_dir / "index.html").read_text(encoding="utf-8")


@app.get("/api/health")
def health() -> dict[str, object]:
    return {
        "status": "ok",
        "cameraRunning": is_camera_running(),
        "knownFaceCount": len(known_faces_store.faces),
        "streamError": stream_state["error"],
    }


@app.get("/api/known-faces")
def known_faces() -> dict[str, object]:
    """Expose loaded identities and non-fatal image warnings to the UI."""
    return {
        "names": known_faces_store.names,
        "warnings": [
            {"fileName": warning.file_name, "message": warning.message}
            for warning in known_faces_store.warnings
        ],
    }


@app.post("/api/start")
def start_camera(
    camera_index: int = Query(default=settings.camera_index, ge=0),
) -> JSONResponse:
    """Open the requested webcam before the browser subscribes to /video-feed."""
    global camera

    with camera_lock:
        camera.release()
        camera = Webcam(camera_index=camera_index)
        stream_state["error"] = None

        try:
            camera.open()
        except CameraError as error:
            return JSONResponse(
                status_code=400,
                content={"status": "error", "message": str(error)},
            )

    return JSONResponse(
        content={
            "status": "started",
            "message": f"Webcam {camera_index} is running.",
        }
    )


@app.post("/api/stop")
def stop_camera() -> dict[str, str]:
    """Release the webcam and reset any stream error shown in the UI."""
    with camera_lock:
        camera.release()
        stream_state["error"] = None
    return {"status": "stopped", "message": "Camera stopped."}


@app.post("/api/shutdown")
def shutdown_app() -> dict[str, str]:
    """Stop the local desktop-style server after the UI confirms shutdown."""
    # Schedule the process exit before touching the camera. If the MJPEG stream
    # is busy reading a frame, shutdown must still complete instead of waiting
    # behind the camera lock and forcing the user back to Ctrl+C.
    Timer(0.6, lambda: os._exit(0)).start()

    if camera_lock.acquire(blocking=False):
        try:
            camera.release()
            stream_state["error"] = None
        finally:
            camera_lock.release()

    return {"status": "shutting_down", "message": "Application is closing."}


@app.get("/api/stream-status")
def stream_status() -> dict[str, object]:
    return {
        "cameraRunning": is_camera_running(),
        "streamError": stream_state["error"],
    }


def is_camera_running() -> bool:
    with camera_lock:
        return camera.is_open


def generate_frames(
    tolerance: float,
    detection_model: str,
) -> Generator[bytes, None, None]:
    """Yield processed frames in MJPEG format for the browser image element."""
    if cv2 is None:
        return

    with camera_lock:
        active_camera = camera

    # Capture the camera object and settings for this stream. If the user starts
    # another camera session, this generator exits instead of reading stale state.
    stream_settings = AppSettings(
        known_faces_dir=settings.known_faces_dir,
        camera_index=active_camera.camera_index,
        tolerance=tolerance,
        detection_model=detection_model,
        frame_thickness=settings.frame_thickness,
        font_thickness=settings.font_thickness,
    )

    while active_camera.is_open:
        try:
            with camera_lock:
                if active_camera is not camera or not active_camera.is_open:
                    break
                frame = active_camera.read()
            result = recognize_frame(frame, known_faces_store, stream_settings)
            output = draw_recognition_result(frame, result, stream_settings)
            ok, buffer = cv2.imencode(".jpg", output)
            if not ok:
                stream_state["error"] = "The processed frame could not be encoded."
                time.sleep(0.03)
                continue
            stream_state["error"] = None

            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n" + buffer.tobytes() + b"\r\n"
            )
        except CameraError as error:
            stream_state["error"] = str(error)
            with camera_lock:
                if active_camera is camera:
                    active_camera.release()
            break
        except Exception as error:
            stream_state["error"] = f"Live recognition failed: {error}"
            with camera_lock:
                if active_camera is camera:
                    active_camera.release()
            break


@app.get("/video-feed")
def video_feed(
    tolerance: float = Query(default=settings.tolerance, ge=0.1, le=1.0),
    detection_model: str = Query(
        default=settings.detection_model,
        pattern="^(hog|cnn)$",
    ),
) -> StreamingResponse:
    """Stream the live recognition feed as multipart JPEG frames."""
    return StreamingResponse(
        generate_frames(tolerance=tolerance, detection_model=detection_model),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )


def run() -> None:
    """Run the local server and open the browser for packaged/CLI launches."""
    if os.getenv("LIVE_FACE_RECOGNITION_NO_BROWSER") != "1":
        Timer(1.0, lambda: webbrowser.open("http://127.0.0.1:8000")).start()
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=8000,
        reload=False,
    )


if __name__ == "__main__":
    run()
