# Live Video Face Recognition

Local webcam application for detecting and recognizing faces in a real-time video stream.

The project runs a FastAPI backend, serves a local browser dashboard, reads frames from a webcam with OpenCV, detects faces with dlib, compares them against local known-face images, and displays recognition labels on the processed stream.

## Features

- Real-time webcam face detection and recognition.
- Local dashboard for starting, stopping, configuring, and closing the app.
- Adjustable camera index, recognition tolerance, and detection model.
- Local `known_faces/` directory for reference images.
- No cloud services, external identity APIs, or remote image storage.
- Automated tests for configuration and recognition behavior.
- Windows executable build with PyInstaller.
- Optional Dockerfile for reproducible dependency validation and container experiments.

## Tech Stack

- Python 3.12
- FastAPI
- Uvicorn
- OpenCV
- dlib / dlib-bin
- face-recognition-models
- NumPy
- Pillow
- HTML, CSS, JavaScript
- pytest
- PyInstaller

## Project Structure

```text
.
|-- known_faces/
|   `-- .gitkeep
|-- src/
|   `-- face_recognition_app/
|       |-- camera.py
|       |-- config.py
|       |-- face_api.py
|       |-- main.py
|       |-- schemas.py
|       |-- vision.py
|       `-- web/
|           |-- app.js
|           |-- index.html
|           `-- styles.css
|-- tests/
|   |-- test_config.py
|   `-- test_vision.py
|-- build_windows_exe.bat
|-- build_windows_exe.ps1
|-- Dockerfile
|-- LICENSE
|-- LiveFaceRecognition.spec
|-- pyproject.toml
|-- run_windows_app.bat
`-- README.md
```

## How It Works

1. The backend loads reference images from `known_faces/`.
2. Each valid reference image is converted into a face embedding.
3. The dashboard opens the selected local webcam through the backend.
4. OpenCV reads webcam frames.
5. dlib detects faces in each frame.
6. The app computes embeddings for detected faces.
7. Live embeddings are compared with the known-face embeddings.
8. Matches under the selected tolerance are labeled with the image file name.
9. Unmatched faces are labeled as `Unknown`.
10. The processed frames are streamed back to the dashboard as MJPEG.

## Requirements

- Windows is the primary supported local workflow.
- Python `3.12.x` is recommended and tested.
- A local webcam.
- Clear reference images for the people you want to recognize.

Python `3.13+` is intentionally not targeted because the native computer-vision dependencies are more reliable on Python 3.12 on Windows.

## Known Faces

Place one image per known person in `known_faces/`.

Example:

```text
known_faces/
  Alice.jpg
  Bob.png
```

The file name without extension becomes the label shown in the live stream. For example, `Alice.jpg` appears as `Alice`.

For best results:

- Use one visible face per image.
- Use clear, front-facing photos.
- Avoid blurry, dark, or heavily angled images.
- Use meaningful file names because they become recognition labels.

Personal face images are ignored by Git. Only `known_faces/.gitkeep` is tracked so the folder exists after cloning.

## Run From Source

### One-click Windows launcher

For a Windows user who has cloned the repository and has Python 3.12 installed, the easiest option is:

```text
run_windows_app.bat
```

Double-clicking this file will:

- create `.venv/` if it does not already exist;
- install the application dependencies;
- create `known_faces/` if needed;
- start the local app;
- open the dashboard in the default browser.

Use **Exit App** in the dashboard to close the local server.

### Manual setup

Create a virtual environment with Python 3.12:

```powershell
py -3.12 -m venv .venv
```

If the `py` launcher is not available, use your Python 3.12 executable directly:

```powershell
python -m venv .venv
```

Activate the virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install the project and development dependencies:

```powershell
python -m pip install -e ".[dev]"
```

Run the tests:

```powershell
python -m pytest -q
```

The test configuration uses `.tmp/pytest` as a local temporary directory. This avoids Windows permission issues with some global temp folders.

Start the app:

```powershell
live-face-recognition
```

The command starts the local FastAPI server and opens the dashboard in your default browser.

If you prefer to run Uvicorn directly:

```powershell
python -m uvicorn face_recognition_app.main:app --app-dir src --host 127.0.0.1 --port 8000
```

Open the dashboard:

```text
http://127.0.0.1:8000
```

Use **Exit App** in the dashboard to close the local server. If you started Uvicorn directly and the browser is unavailable, you can also stop the terminal process with `Ctrl + C`.

## Build Windows Executable

The project includes scripts for creating a local Windows executable with PyInstaller.

First create and activate a Python 3.12 virtual environment, then run:

```powershell
.\build_windows_exe.bat
```

Alternatively, run the PowerShell script directly:

```powershell
.\build_windows_exe.ps1
```

The build script will:

- install the project with development dependencies;
- run the automated tests;
- build the executable with PyInstaller;
- create `dist/LiveFaceRecognition/known_faces/`.

The executable is created at:

```text
dist/LiveFaceRecognition/LiveFaceRecognition.exe
```

To use the packaged app:

1. Add known-face images to `dist/LiveFaceRecognition/known_faces/`.
2. Run `dist/LiveFaceRecognition/LiveFaceRecognition.exe`.
3. The app opens the local dashboard at `http://127.0.0.1:8000`.
4. Use **Exit App** in the dashboard to close the local server.

The `dist/` and `build/` directories are generated artifacts and are intentionally ignored by Git.

## Dashboard Controls

### Start

Opens the selected local webcam and starts the processed video stream.

### Stop

Releases the active webcam and stops the stream.

### Exit App

Stops the camera, shuts down the local server, and closes the packaged app process.

### Camera Index

Selects which camera OpenCV should open.

- `0` usually means the default webcam.
- `1`, `2`, and higher values may refer to external or virtual cameras.

### Tolerance

Controls how strict the recognition match must be.

- Lower values, such as `0.45`, are stricter and reduce false positives.
- Higher values, such as `0.60`, are more permissive but can increase false positives.

### Detection Model

- `HOG (CPU)` is the recommended default for most local machines.
- `CNN (experimental)` is heavier and may be slow without a suitable GPU-oriented dlib setup.

## API Endpoints

| Endpoint | Method | Purpose |
| --- | --- | --- |
| `/` | `GET` | Serves the dashboard. |
| `/api/health` | `GET` | Reports app health, camera state, known-face count, and stream errors. |
| `/api/known-faces` | `GET` | Lists loaded known faces and image-loading warnings. |
| `/api/start` | `POST` | Opens the selected webcam. |
| `/api/stop` | `POST` | Releases the webcam. |
| `/api/shutdown` | `POST` | Closes the local application process. |
| `/api/stream-status` | `GET` | Reports whether the stream is active and whether an error occurred. |
| `/video-feed` | `GET` | Streams processed webcam frames as MJPEG. |

## Testing

Automated tests cover:

- default configuration;
- custom `KNOWN_FACES_DIR`;
- supported image extensions;
- missing known-face directory behavior;
- no-face image warnings;
- corrupt image warnings;
- multiple-face image warnings;
- safe `Unknown` behavior when no known faces exist;
- best-match recognition behavior.

Run:

```powershell
python -m pytest -q
```

## Windows Dependency Note

The original `face_recognition` package commonly requires compiling `dlib` on Windows. This project avoids that fragile setup by using:

- `dlib-bin` on Windows;
- `dlib` on non-Windows systems;
- `face-recognition-models` for the pretrained model files;
- a small internal adapter in `src/face_recognition_app/face_api.py`.

This keeps the recognition workflow close to the original face-recognition API while making local Windows setup more predictable.

## Docker

Docker support is optional. It is useful for validating the Python environment in a reproducible container, but webcam access from inside Docker depends on the operating system, container runtime, and device permissions.

The primary supported end-user workflow is the Windows executable because this application is webcam-first and needs access to local hardware.

Build:

```powershell
docker build -t live-face-recognition .
```

Run:

```powershell
docker run --rm -p 8000:8000 live-face-recognition
```

That command starts the web server in the container, but it does not automatically expose your host webcam to Docker. If you want to experiment with recognition inside a container, you must also pass the camera device and mount your local `known_faces/` directory according to your operating system and Docker runtime.

## Limitations

- Accuracy depends on lighting, camera quality, image quality, and face angle.
- The app is not designed for production biometric identity verification.
- `CNN (experimental)` may be slow on CPU-only machines.
- Webcam access from Docker is platform-specific.
- Known faces are loaded from local image files, not from a database.

## Privacy

This is a local-first computer vision project. Use it only with consent from the people being recognized.

The project should not be used for surveillance, access control, attendance tracking, or production biometric identity decisions without legal, ethical, and security review.

## License

This project is licensed under the MIT License. See `LICENSE` for details.
