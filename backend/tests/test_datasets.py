"""All files in these tests are temporary synthetic fixtures, not project data."""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

from fastapi.testclient import TestClient
from pydantic import ValidationError
import pytest

from backend.app.config import Settings
from backend.app.main import create_app
from backend.app.schemas.dataset import Dataset, DatasetRegistry, ValidationReport
from backend.app.services.dataset_service import DatasetService, RegistryError


@pytest.fixture
def registry(settings, tmp_path):
    class SyntheticOnlyService(DatasetService):
        """Test-only writer: synthetic acquisition fixtures are never labelled real."""
        def register(self, dataset):
            return super().register(dataset.model_copy(update={"data_category": "synthetic"}))
    configured = Settings(_env_file=None, project_root=tmp_path)
    service = SyntheticOnlyService(configured)
    service.save(DatasetRegistry())
    return service, configured


def fixture_entry(**changes):
    return Dataset(dataset_id="fixture", name="Synthetic test fixture", data_category="synthetic", **changes)


def test_register_update_and_preserve(registry):
    service, _ = registry
    service.register(fixture_entry())
    service.register(Dataset(dataset_id="other", name="Other fixture", data_category="synthetic"))
    service.register(fixture_entry(description="Updated"))
    assert len(service.load().datasets) == 2
    assert service.get("fixture").description == "Updated"
    assert service.get("other") is not None
    assert service.get("unknown") is None
    assert service.get("fixture").license is None


def test_status_and_checksum(registry):
    service, _ = registry
    path = service.root / "fixture.txt"
    path.write_bytes(b"synthetic fixture\n")
    service.register(fixture_entry(local_path="fixture.txt"))
    downloaded = service.update("fixture", status="downloaded")
    assert downloaded.status == "downloaded"
    fingerprint = service.fingerprint(downloaded)
    assert fingerprint["sha256_checksum"] == hashlib.sha256(path.read_bytes()).hexdigest()
    assert fingerprint["file_size_bytes"] == len(path.read_bytes())
    report = ValidationReport(valid=True, kind="test", checked_at=datetime.now(timezone.utc))
    validated = service.record_validation("fixture", report)
    assert validated.status == "validated"
    assert service.public_entry(validated)["validation_current"] is True
    path.write_text("changed fixture")
    assert service.public_entry(validated)["status"] == "downloaded"
    invalid = report.model_copy(update={"valid": False, "errors": ["Synthetic validation failure"]})
    assert service.record_validation("fixture", invalid).status == "invalid"
    path.unlink()
    assert service.public_entry(validated)["status"] == "unavailable"
    assert service.record_validation("fixture", invalid).status == "unavailable"


@pytest.mark.parametrize("path", ["../outside.csv", "/tmp/outside.csv", "data/../../outside", "C:\\data.csv", ""])
def test_unsafe_metadata_paths(path):
    with pytest.raises(ValidationError):
        fixture_entry(local_path=path)


def test_symlink_escape(registry, tmp_path):
    service, _ = registry
    (service.root / "outside").symlink_to(service.root.parent, target_is_directory=True)
    with pytest.raises(RegistryError):
        service.register(fixture_entry(local_path="outside/private.csv"))
    assert service.load().datasets == []


@pytest.mark.parametrize("payload", ["{", '{"datasets": {}}', '{"datasets": [{"name":"bad"}]}'])
def test_invalid_manifest_is_not_overwritten(registry, payload):
    service, _ = registry
    service.manifest.write_text(payload)
    with pytest.raises(RegistryError):
        service.register(fixture_entry())
    assert service.manifest.read_text() == payload


def test_duplicate_manifest_ids(registry):
    service, _ = registry
    entry = fixture_entry().model_dump(mode="json")
    service.manifest.write_text(json.dumps({"datasets": [entry, entry]}))
    with pytest.raises(RegistryError):
        service.load()


def test_atomic_write_failure_preserves_registry(registry, monkeypatch):
    service, _ = registry
    service.register(fixture_entry())
    before = service.manifest.read_bytes()
    def fail(*args):
        raise OSError("synthetic replace failure")
    monkeypatch.setattr("backend.app.services.dataset_service.os.replace", fail)
    with pytest.raises(OSError):
        service.update("fixture", description="Must not be persisted")
    assert service.manifest.read_bytes() == before
    assert list(service.manifest.parent.glob(".manifest-*.tmp")) == []


@pytest.mark.parametrize("changes", [
    {"data_category": "invented"}, {"status": "ready"}, {"status": "validated", "local_path": "file"},
    {"sha256_checksum": "invalid"}, {"file_size_bytes": -1},
    {"acquisition_timestamp": "2025-12-26T00:00:00"},
    {"observation_start": "2025-12-28T00:00:00Z", "observation_end": "2025-12-26T00:00:00Z"},
    {"bounding_box": [4, 3, 1, 2]},
])
def test_metadata_validation(changes):
    payload = fixture_entry().model_dump()
    with pytest.raises(ValidationError):
        Dataset.model_validate({**payload, **changes})


def test_api_metadata_status_and_unknown(registry):
    service, configured = registry
    service.register(fixture_entry(local_path="missing.csv", status="downloaded", required=True))
    with TestClient(create_app(configured)) as client:
        response = client.get("/api/v1/datasets")
        assert response.status_code == 200
        assert response.json()["missing_required_datasets"] == ["fixture"]
        assert response.json()["ready_for_analysis"] is False
        assert response.json()["simulation_ready"] is False
        assert client.get("/api/v1/datasets/status").json() == response.json()
        single = client.get("/api/v1/datasets/fixture")
        assert single.status_code == 200
        assert single.json()["status"] == "unavailable"
        assert single.json()["registered_status"] == "downloaded"
        assert single.json()["local_file_exists"] is False
        assert str(service.root) not in single.text
        assert client.get("/api/v1/datasets/not_found").status_code == 404


def test_invalid_registry_api_is_safe(registry):
    service, configured = registry
    service.manifest.write_text("broken JSON")
    with TestClient(create_app(configured)) as client:
        response = client.get("/api/v1/datasets/status")
        assert response.status_code == 503
        assert str(service.root) not in response.text


def test_empty_registry_not_ready(registry):
    service, _ = registry
    assert service.availability()["ready_for_analysis"] is False


def test_weather_csv_import_preserves_raw_and_validates(registry, monkeypatch):
    from backend.app.geospatial.study_area import load_scenario
    from backend.tests.test_validation import weather_fixture
    from scripts import acquire_weather
    service, configured = registry
    scenario_path = service.root / "data/scenarios/hannes_2025.json"
    scenario_path.parent.mkdir(parents=True)
    scenario_path.write_text(load_scenario().model_dump_json())
    source = service.root / "synthetic_input.csv"
    weather_fixture(source)
    before = source.read_bytes()
    monkeypatch.setattr(acquire_weather, "get_settings", lambda: configured)
    monkeypatch.setattr(acquire_weather, "DatasetService", lambda settings: service)
    monkeypatch.setattr("sys.argv", ["acquire_weather", "--import-csv", str(source)])
    acquire_weather.main()
    assert service.get("fmi_weather").status == "validated"
    assert all(entry.data_category == "synthetic" for entry in service.load().datasets)
    assert (service.root / "data/raw/fmi/imports/synthetic_input.csv").read_bytes() == before
    assert source.read_bytes() == before


def test_roads_offline_import_preserves_graph(registry, monkeypatch):
    import osmnx as ox
    from backend.app.geospatial.study_area import load_scenario
    from backend.tests.test_validation import graph_fixture
    from scripts import acquire_roads
    service, configured = registry
    scenario_path = service.root / "data/scenarios/hannes_2025.json"
    scenario_path.parent.mkdir(parents=True)
    scenario_path.write_text(load_scenario().model_dump_json())
    source = service.root / "synthetic_experiment"
    source.mkdir()
    ox.save_graphml(graph_fixture(), source / "roads.graphml")
    before = (source / "roads.graphml").read_bytes()
    monkeypatch.setattr(acquire_roads, "get_settings", lambda: configured)
    monkeypatch.setattr(acquire_roads, "DatasetService", lambda settings: service)
    def forbid(*args, **kwargs):
        raise AssertionError("Offline acquisition must not call a provider")
    monkeypatch.setattr(ox, "graph_from_point", forbid)
    monkeypatch.setattr("sys.argv", ["acquire_roads", "--offline", "--source-dir", str(source)])
    acquire_roads.main()
    entry = service.get("osm_roads")
    assert entry.status == "validated"
    assert entry.validation.details["edges"] == 2
    assert service.resolve_path(entry.local_path).read_bytes() == before
    assert service.get("osm_roads_geojson").status == "validated"


def test_validated_dataset_api_and_changed_file(registry):
    service, configured = registry
    (service.root / "fixture.txt").write_text("synthetic fixture")
    service.register(fixture_entry(local_path="fixture.txt", required=True))
    service.record_validation("fixture", ValidationReport(valid=True, kind="test", checked_at=datetime.now(timezone.utc)))
    with TestClient(create_app(configured)) as client:
        response = client.get("/api/v1/datasets/fixture")
        assert response.json()["status"] == "validated"
        assert response.json()["validation"]["valid"] is True
        assert client.get("/api/v1/datasets/status").json()["missing_required_datasets"] == []
        (service.root / "fixture.txt").write_text("modified synthetic fixture")
        assert client.get("/api/v1/datasets/fixture").json()["status"] == "downloaded"
        assert client.get("/api/v1/datasets/status").json()["missing_required_datasets"] == ["fixture"]
