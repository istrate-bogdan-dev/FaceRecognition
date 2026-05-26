from pathlib import Path

from face_recognition_app.config import AppSettings, default_known_faces_dir, project_root


def test_project_root_points_to_repository_root():
    root = project_root()

    assert (root / "known_faces").exists()


def test_default_settings_are_live_webcam_first():
    settings = AppSettings()

    assert settings.camera_index == 0
    assert settings.tolerance == 0.6
    assert settings.detection_model == "hog"
    assert settings.frame_thickness == 3
    assert settings.font_thickness == 2
    assert settings.known_faces_dir == project_root() / "known_faces"
    assert isinstance(settings.known_faces_dir, Path)


def test_known_faces_dir_can_be_configured_with_environment(monkeypatch, tmp_path):
    custom_dir = tmp_path / "faces"
    monkeypatch.setenv("KNOWN_FACES_DIR", str(custom_dir))

    assert default_known_faces_dir() == custom_dir.resolve()
