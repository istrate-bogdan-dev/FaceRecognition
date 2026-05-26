# -*- mode: python ; coding: utf-8 -*-

from PyInstaller.utils.hooks import collect_data_files


block_cipher = None

model_files = collect_data_files("face_recognition_models")
web_files = [
    (
        "src/face_recognition_app/web/index.html",
        "face_recognition_app/web",
    ),
    (
        "src/face_recognition_app/web/styles.css",
        "face_recognition_app/web",
    ),
    (
        "src/face_recognition_app/web/app.js",
        "face_recognition_app/web",
    ),
]

a = Analysis(
    ["src/face_recognition_app/main.py"],
    pathex=["src"],
    binaries=[],
    datas=model_files + web_files,
    hiddenimports=[
        "cv2",
        "dlib",
        "face_recognition_models",
        "uvicorn.logging",
        "uvicorn.loops",
        "uvicorn.loops.auto",
        "uvicorn.protocols",
        "uvicorn.protocols.http",
        "uvicorn.protocols.http.auto",
        "uvicorn.protocols.websockets",
        "uvicorn.protocols.websockets.auto",
        "uvicorn.lifespan",
        "uvicorn.lifespan.on",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="LiveFaceRecognition",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="LiveFaceRecognition",
)
