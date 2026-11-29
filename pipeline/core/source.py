"""The contract every data source implements.

A source does two things:

* ``fetch``   – download raw files (cached; see core.fetch)
* ``process`` – turn raw files into a tidy JSON-able dict, saved as
                data/interim/<id>.json

Sources know nothing about hexes, cities or the UI. Combining sources into
what the map shows is the job of the builders in pipeline/build/.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path

from . import fetch
from .paths import RAW


@dataclass(frozen=True)
class SourceInfo:
    id: str
    title: str
    publisher: str
    homepage: str
    license: str
    description: str
    used_for: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


class Source:
    info: SourceInfo

    @property
    def id(self) -> str:
        return self.info.id

    @property
    def raw_dir(self) -> Path:
        return RAW / self.id

    @property
    def offline(self) -> bool:
        """True under --offline: use cached files only and skip discovery requests."""
        return fetch.OFFLINE

    def download(
        self, url: str, rel_path: str, *, force: bool = False, headers: dict | None = None, expect_binary: bool = False
    ) -> Path:
        return fetch.download(self.id, url, rel_path, force=force, headers=headers, expect_binary=expect_binary)

    def download_prefix(self, url: str, rel_path: str, prefix: str, *, header_start: str = "", force: bool = False) -> Path:
        """Header + the block of lines starting with `prefix` only (see fetch.download_prefix)."""
        return fetch.download_prefix(self.id, url, rel_path, prefix, header_start=header_start, force=force)

    def download_or_manual(
        self, url: str, rel_path: str, *, delivered: str, delivered_by: str, note: str = "",
        validate=None, force: bool = False,
    ) -> Path:
        """`url` through download() (skipped under --offline); if that fails, or `validate(path)` raises ValueError on
        what came back, the hand-delivered copy in data/manual/<id>/ (see fetch.adopt_manual), recorded as such with
        `url` as its declared, unverified address. A cached raw file is reused, whichever way it arrived."""
        dest = self.raw_dir / rel_path
        if dest.exists() and rel_path in fetch.read_manifest(self.id) and not force:
            return dest
        if not self.offline:
            try:
                path = self.download(url, rel_path, force=force)
                if validate is not None:
                    try:
                        validate(path)
                    except ValueError:
                        self.discard(rel_path)
                        raise
                return path
            except Exception as exc:  # unreachable, refused (HTTP 403 browser check), or not the expected file
                print(f"      {url} failed ({exc}); looking for a hand-delivered copy")
        return fetch.adopt_manual(self.id, rel_path, declared_url=url, delivered=delivered, delivered_by=delivered_by,
                                  note=note, force=force)

    def discard(self, rel_path: str) -> None:
        """Forget a bad cached file (and its manifest entry) so the next fetch retries it."""
        fetch.discard(self.id, rel_path)

    def fetch(self, force: bool = False) -> None:
        raise NotImplementedError

    def process(self) -> dict:
        """Return processed data.

        May include "vintage" (e.g. "ACS 2025 1-year") and "_files" (raw files actually
        used, relative to data/raw/<id>/; the Almanac cites only those).
        """
        raise NotImplementedError
