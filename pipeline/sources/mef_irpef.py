"""MEF, IRPEF returns by municipality (F10): taxpayers and total declared income."""

from __future__ import annotations

from ..core.source import Source, SourceInfo

YEAR = 2024
URL = ("https://www1.finanze.gov.it/finanze/analisi_stat/public/v_4_0_0/contenuti/"
       f"Redditi_e_principali_variabili_IRPEF_su_base_comunale_CSV_{YEAR}.zip")
FILE = f"Redditi_e_principali_variabili_IRPEF_su_base_comunale_CSV_{YEAR}.zip"


class MefIrpef(Source):
    info = SourceInfo(id="mef_irpef", title="t", publisher="MEF", homepage="h", license="l", description="d")

    def fetch(self, force=False):
        self.download(URL, FILE, force=force, expect_binary=True)
