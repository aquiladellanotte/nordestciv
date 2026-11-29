"""ISTAT ATECO 2007 classification of economic activities: codes and Italian titles (structure file).

The static xlsx of the classification's structure, "ATECO 2007 aggiornamento 2022", the latest update of ATECO 2007
(the classification of the ASIA 2024 figures). It gives the districts file an official title for every activity code
it shows; the districts builder refuses an ASIA code that is not in it. The SDMX codelists are not used. Titles of
sections, divisions and groups are published in capitals (sentence_case() is the one rewriting applied to them).
"""

from __future__ import annotations

from typing import Iterable

from ..core.source import Source, SourceInfo
from ._resource_util import xlsx_rows

URL = "https://www.istat.it/wp-content/uploads/2022/03/Struttura-ATECO-2007-aggiornamento-2022.xlsx"
FILE = "Struttura-ATECO-2007-aggiornamento-2022.xlsx"
HEADER = "Codice"  # column A of the header row starts with it ("Codice\nAteco 2007\naggiornamento 2022")
LEVELS = {1: "sections", 2: "divisions", 3: "groups", 4: "classes", 5: "categories", 6: "subcategories"}
EXPECTED = {"sections": 21, "divisions": 88, "groups": 272}  # ATECO 2007 = NACE Rev. 2 at these levels


def code_key(code: str) -> str:
    """'32.50.5' -> '32505': the dotless form the ASIA codes use (sections stay one letter)."""
    return code.strip().replace(".", "")


def parse(rows: Iterable[dict[str, str]]) -> dict[str, dict[str, str]]:
    """{level: {dotless code: title as published}, "section_of": {division: section}}; raises on a duplicate or
    unknown code form. The file lists each section before its divisions, which is how a division finds its section."""
    out: dict[str, dict[str, str]] = {name: {} for name in LEVELS.values()}
    section_of: dict[str, str] = {}
    section = None
    header = False
    for row in rows:
        a, title = row.get("A", "").strip(), " ".join(row.get("B", "").split())
        if not header:
            header = a.startswith(HEADER)
            continue
        if not a:
            continue
        key = code_key(a)
        if not ((len(key) == 1 and key.isalpha() and key.isupper()) or (key.isdigit() and len(key) in LEVELS)):
            raise ValueError(f"{FILE}: unexpected code {a!r}")
        level = LEVELS[len(key)]
        if key in out[level]:
            raise ValueError(f"{FILE}: code {a!r} listed twice")
        if not title:
            raise ValueError(f"{FILE}: code {a!r} without a title")
        out[level][key] = title
        if level == "sections":
            section = key
        elif level == "divisions":
            if section is None:
                raise ValueError(f"{FILE}: division {a!r} before any section")
            section_of[key] = section
    if not header:
        raise ValueError(f"{FILE}: header row not found")
    out["section_of"] = section_of
    return out


def sentence_case(title: str) -> str:
    """Titles of sections, divisions and groups are published in capitals: first letter capital, rest lower case."""
    t = title.lower()
    return t[:1].upper() + t[1:]


class IstatAteco(Source):
    info = SourceInfo(
        id="istat_ateco",
        title="Classificazione delle attività economiche ATECO 2007 (aggiornamento 2022), struttura",
        publisher="Istat",
        homepage="https://www.istat.it/classificazione/documenti-ateco/",
        license="CC BY 4.0. Fonte: Istat, Classificazione delle attività economiche ATECO 2007 aggiornamento 2022",
        description="Codici e titoli ufficiali di sezioni, divisioni e gruppi della classificazione ATECO 2007.",
        used_for=["Distretti: titoli dei settori"],
    )

    def fetch(self, force=False):
        self.download(URL, FILE, force=force, expect_binary=True)

    def process(self):
        levels = parse(xlsx_rows(self.raw_dir / FILE))
        for level, n in EXPECTED.items():
            if len(levels[level]) != n:
                raise ValueError(f"{FILE}: {len(levels[level])} {level}, expected {n}")
        print("    " + ", ".join(f"{len(levels[k])} {k}" for k in LEVELS.values()))
        return {"vintage": "ATECO 2007 aggiornamento 2022", "_files": [FILE], "version": "ATECO 2007 aggiornamento 2022",
                **levels}
