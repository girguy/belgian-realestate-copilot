"""Load and validate config/sources.yml, the catalog of the RAG corpus sources."""

from collections import Counter
from datetime import date
from pathlib import Path
from typing import Literal, Self

import yaml
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    field_validator,
    model_validator,
)

# Region code + two digits, e.g. WAL-01. Used as a folder name in the landing volume
# and as a for_each input, so it must stay path-safe.
SOURCE_ID_PATTERN = r"^[A-Z]{3}-\d{2}$"

Topic = Literal[
    "registration_duties",
    "residential_leases",
    "epb",
    "renovation_grants",
    "cadastral_income",
    "property_tax",
]


class Source(BaseModel):
    """One source of the corpus: a web page or a document."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, frozen=True)

    id: str = Field(pattern=SOURCE_ID_PATTERN)
    url: HttpUrl
    title: str = Field(min_length=1)
    publisher: str = Field(min_length=1)
    authority: Literal["official", "professional"]
    region: Literal["wallonie", "bruxelles", "flandre", "federal"]
    topics: frozenset[Topic] = Field(min_length=1)
    language: Literal["fr", "nl"]
    format: Literal["html", "pdf"]
    effective_from: date | None = None
    enabled: bool = True

    @field_validator("url")
    @classmethod
    def _require_https(cls, url: HttpUrl) -> HttpUrl:
        if url.scheme != "https":
            raise ValueError("url must use https")
        return url


class SourceCatalog(BaseModel):
    """Every source in sources.yml, enabled or not."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    sources: tuple[Source, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _require_unique_ids(self) -> Self:
        counts = Counter(source.id for source in self.sources)
        duplicates = sorted(sid for sid, count in counts.items() if count > 1)
        if duplicates:
            raise ValueError(f"duplicate source ids: {', '.join(duplicates)}")
        return self

    @property
    def enabled(self) -> tuple[Source, ...]:
        """The sources to ingest."""
        return tuple(source for source in self.sources if source.enabled)


def load_source_catalog(path: str | Path) -> SourceCatalog:
    """Read and validate a sources.yml file.

    Raises pydantic.ValidationError when the content is invalid, empty file included.
    """
    with Path(path).open(encoding="utf-8") as file:
        raw_config = yaml.safe_load(file)
    return SourceCatalog.model_validate(raw_config)
