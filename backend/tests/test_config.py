from pathlib import Path
import pytest
from pydantic import ValidationError
from backend.app.config import PROJECT_ROOT, Settings


def test_defaults(settings):
    assert settings.app_name == "CutOff Rehearse"
    assert settings.app_version == "0.1.0"
    assert settings.environment == "development"
    assert settings.host == "127.0.0.1"
    assert settings.port == 8000
    assert settings.debug is False
    assert settings.default_study_region == "Pirkanmaa"
    assert settings.initial_development_area == "Pirkkala"
    assert settings.metric_crs == "EPSG:3067"
    assert settings.geographic_crs == "EPSG:4326"


def test_paths(settings):
    for name, suffix in {"raw_data_dir": "raw", "processed_data_dir": "processed",
                         "scenario_dir": "scenarios", "results_dir": "results"}.items():
        path = getattr(settings, name)
        assert path == PROJECT_ROOT / "data" / suffix
        assert path.is_dir()
    assert settings.dataset_manifest_path == PROJECT_ROOT / "data/manifest.json"
    assert settings.dataset_manifest_path.is_file()


def test_working_directory_independence(settings, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    assert Settings(_env_file=None).model_dump() == settings.model_dump()
    assert Settings(_env_file=None, project_root=".").project_root == PROJECT_ROOT


def test_custom_paths(settings, tmp_path):
    configured = Settings(_env_file=None, project_root=tmp_path, raw_data_dir="inputs",
                          results_dir=tmp_path / "outputs")
    assert configured.raw_data_dir == tmp_path / "inputs"
    assert configured.results_dir == tmp_path / "outputs"
    assert configured.dataset_manifest_path == tmp_path / "data/manifest.json"


def test_environment_overrides(settings, monkeypatch):
    monkeypatch.setenv("CUTOFF_PORT", "8100")
    monkeypatch.setenv("CUTOFF_DEBUG", "true")
    monkeypatch.setenv("CUTOFF_CORS_ORIGINS", '["http://localhost:9000"]')
    configured = Settings(_env_file=None)
    assert configured.port == 8100
    assert configured.debug is True
    assert configured.cors_origins == ["http://localhost:9000"]


def test_example_env(settings, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    configured = Settings(_env_file=PROJECT_ROOT / ".env.example")
    assert configured.model_dump() == settings.model_dump()


@pytest.mark.parametrize("overrides", [{"port": 0}, {"port": 65536}, {"api_prefix": "api/v1"}, {"api_prefix": "/api/v1/"}])
def test_invalid_configuration(settings, overrides):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **overrides)
