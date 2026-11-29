"""ISPRA IdroGEO (F12)."""

from __future__ import annotations

from ..core.source import Source, SourceInfo

URL = "https://idrogeo.isprambiente.it/api/pir/comuni/export?outputFormat=csv"
FILE = "pir_comuni.csv"


class IspraIdrogeo(Source):
    info = SourceInfo(id="ispra_idrogeo", title="t", publisher="ISPRA", homepage="h", license="l", description="d")

    def fetch(self, force=False):
        self.download(URL, FILE, force=force)
