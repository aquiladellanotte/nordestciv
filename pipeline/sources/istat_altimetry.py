"""ISTAT altimetry of municipalities (F11)."""

from __future__ import annotations

from ..core.source import Source, SourceInfo

URL = "https://www.istat.it/wp-content/uploads/2026/02/Altimetria_Comuni-al-31_12_2021.xlsx"
FILE = "Altimetria_Comuni-al-31_12_2021.xlsx"


class IstatAltimetry(Source):
    info = SourceInfo(id="istat_altimetry", title="t", publisher="Istat", homepage="h", license="l", description="d")

    def fetch(self, force=False):
        self.download(URL, FILE, force=force, expect_binary=True)
