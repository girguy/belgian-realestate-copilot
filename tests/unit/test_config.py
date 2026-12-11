from datetime import date
from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from re_copilot.config import load_source_catalog

REPO_ROOT = Path(__file__).resolve().parents[2]

VALID_SOURCE = {
    "id": "WAL-01",
    "url": "https://www.wallonie.be/fr/page",
    "title": "Fiscalité immobilière",
    "publisher": "Service public de Wallonie (SPW)",
    "authority": "official",
    "region": "wallonie",
    "topics": ["registration_duties"],
    "language": "fr",
    "format": "html",
}


def write_catalog(tmp_path: Path, *sources: dict) -> Path:
    path = tmp_path / "sources.yml"
    path.write_text(yaml.safe_dump({"sources": list(sources)}), encoding="utf-8")
    return path


def test_repository_sources_file_is_valid():
    catalog = load_source_catalog(REPO_ROOT / "config" / "sources.yml")
    assert catalog.enabled


def test_minimal_source_loads_with_defaults(tmp_path):
    catalog = load_source_catalog(write_catalog(tmp_path, VALID_SOURCE))

    (source,) = catalog.sources
    assert source.id == "WAL-01"
    assert str(source.url) == "https://www.wallonie.be/fr/page"
    assert source.topics == {"registration_duties"}
    assert source.effective_from is None
    assert source.enabled is True


def test_accepts_str_path(tmp_path):
    catalog = load_source_catalog(str(write_catalog(tmp_path, VALID_SOURCE)))
    assert len(catalog.sources) == 1


def test_effective_from_is_a_date(tmp_path):
    path = write_catalog(tmp_path, {**VALID_SOURCE, "effective_from": "2025-01-01"})
    (source,) = load_source_catalog(path).sources
    assert source.effective_from == date(2025, 1, 1)


def test_duplicate_topics_are_collapsed(tmp_path):
    path = write_catalog(tmp_path, {**VALID_SOURCE, "topics": ["epb", "epb"]})
    (source,) = load_source_catalog(path).sources
    assert source.topics == {"epb"}


@pytest.mark.parametrize(
    "override",
    [
        pytest.param({"id": "../etc"}, id="id-path-traversal"),
        pytest.param({"id": "wal-01"}, id="id-lowercase"),
        pytest.param({"url": "http://www.wallonie.be/fr/page"}, id="url-http"),
        pytest.param({"url": "not a url"}, id="url-invalid"),
        pytest.param({"region": "belgium"}, id="region-unknown"),
        pytest.param({"topics": ["registration_dutie"]}, id="topic-unknown"),
        pytest.param({"topics": []}, id="topics-empty"),
        pytest.param({"authority": "unofficial"}, id="authority-unknown"),
        pytest.param({"language": "en"}, id="language-unknown"),
        pytest.param({"format": "docx"}, id="format-unknown"),
        pytest.param({"title": "   "}, id="title-blank"),
        pytest.param({"effective_from": "next year"}, id="date-invalid"),
        pytest.param({"default": True}, id="unknown-field"),
    ],
)
def test_invalid_source_is_rejected(tmp_path, override):
    with pytest.raises(ValidationError):
        load_source_catalog(write_catalog(tmp_path, {**VALID_SOURCE, **override}))


def test_missing_required_field_is_rejected(tmp_path):
    source = {key: value for key, value in VALID_SOURCE.items() if key != "title"}
    with pytest.raises(ValidationError, match="title"):
        load_source_catalog(write_catalog(tmp_path, source))


def test_duplicate_ids_are_rejected_and_named(tmp_path):
    path = write_catalog(tmp_path, VALID_SOURCE, {**VALID_SOURCE, "title": "Other"})
    with pytest.raises(ValidationError, match="duplicate source ids: WAL-01"):
        load_source_catalog(path)


@pytest.mark.parametrize("content", ["", "sources: []\n", "other: 1\n"])
def test_empty_or_malformed_catalog_is_rejected(tmp_path, content):
    path = tmp_path / "sources.yml"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ValidationError):
        load_source_catalog(path)


def test_enabled_excludes_disabled_sources(tmp_path):
    path = write_catalog(
        tmp_path,
        VALID_SOURCE,
        {**VALID_SOURCE, "id": "WAL-02", "enabled": False},
    )
    catalog = load_source_catalog(path)

    assert [source.id for source in catalog.sources] == ["WAL-01", "WAL-02"]
    assert [source.id for source in catalog.enabled] == ["WAL-01"]


def test_sources_are_immutable(tmp_path):
    (source,) = load_source_catalog(write_catalog(tmp_path, VALID_SOURCE)).sources
    with pytest.raises(ValidationError):
        source.enabled = False
