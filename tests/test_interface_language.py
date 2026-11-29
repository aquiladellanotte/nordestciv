"""Guard for the Italian interface (Phase 5): the public site (web/index.html, web/js/** and web/css/**, not web/dev/)
keeps no unmistakable leftover of the original US map, never names the video game, declares lang="it", and every
string key the code asks for exists in web/js/strings.js, with no empty text.

A static scan with the standard library: literal keys only (t("a.b"), T("a.b") in the advisors, data-t="a.b").
"""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
STRINGS = WEB / "js" / "strings.js"


def site_files():
    """The files of the public site: index.html, every .js and .css outside web/dev/."""
    files = [WEB / "index.html"]
    for ext in ("js", "css"):
        files += [p for p in sorted(WEB.rglob(f"*.{ext}")) if "dev" not in p.relative_to(WEB).parts]
    return files


# --- leftovers of the original ---------------------------------------------------------------------------------------

# US terms that only the original's interface used. Checked in code and markup, not in comments: a comment may say
# what the original did ("the original's ACS tables"), and no comment reaches the page.
US_TERMS = [
    r"United States",
    r"\bU\.S\.",
    r"\bUS\b",            # "US 4,2%" comparisons, "US metros"
    r"\bFIPS\b",          # US state / county codes
    r"lower 48",
    r"\bCensus\b",        # the US Census Bureau (Istat's census is "censimento")
    r"\bACS\b",           # American Community Survey
    r"\bBEA\b",           # Bureau of Economic Analysis
    r"\bCBSA\b",          # US metro areas (the lowercase data field `cbsa` is this map's SLL id, and fine)
]
# The video game's name and its look (project rule 16): not even in comments.
GAME_TERMS = [r"Civilization", r"[Cc]ivilopedia", r"\bCiv\b"]
# The original's address: only as the credit link to usaciv (SPEC section 10, rule 14).
OLD_SITE = "karpathy.ai/usaciv"
OLD_SITE_ALLOWED = {
    # strings.js holds the credit "Basato su usaciv di Andrej Karpathy (licenza MIT)" and its link
    ("js/strings.js", 'usacivUrl: "https://karpathy.ai/usaciv/",'),
}


def code_lines(path):
    """(line number, text) with comments removed: whole comment lines (//, /*, *, <!--) and trailing // comments.

    A rough cut for this code base: a " //" after code starts a comment (no string here holds " //" followed by text
    that matters; URLs are written "https://" with no space before the slashes)."""
    out = []
    in_block = False
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        s = line.strip()
        if in_block:
            if "*/" in s or "-->" in s:
                in_block = False
            continue
        if s.startswith("/*") or s.startswith("<!--"):
            if "*/" not in s and "-->" not in s:
                in_block = True
            continue
        if s.startswith("//") or s.startswith("*"):
            continue
        cut = re.search(r"(^|\s)//\s", line)
        out.append((n, line[: cut.start()] if cut else line))
    return out


class LeftoverTest(unittest.TestCase):
    def test_no_us_terms_in_code(self):
        found = []
        for path in site_files():
            for n, text in code_lines(path):
                for pat in US_TERMS:
                    if re.search(pat, text):
                        found.append(f"{path.relative_to(WEB)}:{n}: {pat} in {text.strip()[:120]}")
        self.assertEqual(found, [], "leftovers of the US original:\n" + "\n".join(found))

    def test_no_game_name_anywhere(self):
        found = []
        for path in site_files():
            for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                for pat in GAME_TERMS:
                    if re.search(pat, line):
                        found.append(f"{path.relative_to(WEB)}:{n}: {line.strip()[:120]}")
        self.assertEqual(found, [], "the video game's name (rule 16):\n" + "\n".join(found))

    def test_old_address_only_in_the_credit(self):
        found = []
        for path in site_files():
            rel = path.relative_to(WEB).as_posix()
            for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if OLD_SITE in line and (rel, line.strip()) not in OLD_SITE_ALLOWED:
                    found.append(f"{rel}:{n}: {line.strip()[:120]}")
        self.assertEqual(found, [], "the original's address outside the credit:\n" + "\n".join(found))
        # ...and the credit itself is there (rule 14: Karpathy's name and the MIT licence stay visible)
        text = STRINGS.read_text(encoding="utf-8")
        self.assertIn("Andrej Karpathy (licenza MIT)", text)
        self.assertIn(OLD_SITE, text)

    def test_page_is_italian(self):
        html = (WEB / "index.html").read_text(encoding="utf-8")
        self.assertRegex(html, r'<html\s+lang="it"')
        self.assertNotRegex(html, r'<html\s+lang="en"')


# --- string keys -----------------------------------------------------------------------------------------------------


def _tokens(src):
    """Tokens of a JS object literal: punctuation, identifiers / numbers and string literals ("...", '...', `...`)."""
    i, n = 0, len(src)
    while i < n:
        c = src[i]
        if c.isspace():
            i += 1
        elif src.startswith("//", i):
            i = src.find("\n", i)
            i = n if i < 0 else i
        elif src.startswith("/*", i):
            i = src.index("*/", i) + 2
        elif c in "{}[]:,":
            yield ("p", c)
            i += 1
        elif c in "\"'`":
            j, buf = i + 1, []
            while src[j] != c:
                if src[j] == "\\":
                    buf.append(src[j + 1])
                    j += 2
                else:
                    buf.append(src[j])
                    j += 1
            yield ("s", "".join(buf))
            i = j + 1
        else:
            m = re.match(r"[A-Za-z_$][\w$]*|-?\d+(\.\d+)?", src[i:])
            if not m:
                raise ValueError(f"strings.js: cannot read {src[i:i + 40]!r}")
            yield ("w", m.group(0))
            i += len(m.group(0))


def _value(tok, first):
    kind, v = first
    if kind == "s" or kind == "w":
        return v
    if v == "[":
        items = []
        while True:
            t = next(tok)
            if t == ("p", "]"):
                return items
            if t == ("p", ","):
                continue
            items.append(_value(tok, t))
    if v == "{":
        obj = {}
        while True:
            t = next(tok)
            if t == ("p", "}"):
                return obj
            if t == ("p", ","):
                continue
            key = t[1]
            assert next(tok) == ("p", ":"), f"strings.js: expected ':' after {key}"
            obj[key] = _value(tok, next(tok))
    raise ValueError(f"strings.js: unexpected {first}")


def load_strings():
    """The `it` object of strings.js as nested dicts / lists / strings."""
    src = STRINGS.read_text(encoding="utf-8")
    start = src.index("const it = {") + len("const it = ")
    end = src.index("\n};", start) + 2
    tok = _tokens(src[start:end])
    return _value(tok, next(tok))


def has_key(tree, key):
    v = tree
    for part in key.split("."):
        if not isinstance(v, dict) or part not in v:
            return False
        v = v[part]
    return True


def leaves(tree, prefix=""):
    if isinstance(tree, dict):
        for k, v in tree.items():
            yield from leaves(v, f"{prefix}{k}.")
    elif isinstance(tree, list):
        for k, v in enumerate(tree):
            yield from leaves(v, f"{prefix}{k}.")
    else:
        yield prefix[:-1], tree


# t("key") not preceded by a word character, a dot or $ (so not cat("…") or obj.t("…")); T("key") in the advisors,
# which reads advisors.<key> (ext/advisors/core/util.js).
T_CALL = re.compile(r"""(?<![\w.$])t\(\s*(["'])([A-Za-z][\w.]*)\1""")
T_ADV = re.compile(r"""(?<![\w.$])T\(\s*(["'])([A-Za-z][\w.]*)\1""")
DATA_T = re.compile(r"""\bdata-t(?:-[a-z-]+)?=(["'])([A-Za-z][\w.]*)\1""")


class StringKeysTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.strings = load_strings()

    def test_strings_file_parses(self):
        for section in ("site", "common", "topbar", "search", "help", "panel", "lenses", "almanac", "share", "map",
                        "advisors", "cityView", "layers"):
            self.assertIn(section, self.strings)

    def test_every_used_key_exists(self):
        missing = []
        for path in site_files():
            text = "\n".join(line for _, line in code_lines(path))  # examples in comments do not count
            rel = path.relative_to(WEB).as_posix()
            keys = [m.group(2) for m in T_CALL.finditer(text)] + [m.group(2) for m in DATA_T.finditer(text)]
            if re.search(r"import\s*\{[^}]*\bT\b[^}]*\}\s*from\s*\"[./]*(core/)?util\.js\"", text) or rel.endswith("advisors/core/util.js"):
                keys += ["advisors." + m.group(2) for m in T_ADV.finditer(text)]
            for k in keys:
                if not has_key(self.strings, k):
                    missing.append(f"{rel}: {k}")
        self.assertEqual(sorted(set(missing)), [], "keys missing from strings.js:\n" + "\n".join(sorted(set(missing))))

    def test_no_empty_text(self):
        empty = [k for k, v in leaves(self.strings) if isinstance(v, str) and not v.strip()]
        self.assertEqual(empty, [], "empty texts in strings.js: " + ", ".join(empty))

    def test_scan_sees_the_keys(self):
        # the scan itself works: a known call is found and resolves
        text = (WEB / "js" / "app" / "help.js").read_text(encoding="utf-8")
        self.assertIn("help.title", [m.group(2) for m in T_CALL.finditer(text)])
        self.assertTrue(has_key(self.strings, "help.title"))
        self.assertFalse(has_key(self.strings, "help.noSuchKey"))
        adv = (WEB / "js" / "ext" / "advisors" / "index.js").read_text(encoding="utf-8")
        self.assertIn("shell.groupWealth", [m.group(2) for m in T_ADV.finditer(adv)])
        self.assertTrue(has_key(self.strings, "advisors.shell.groupWealth"))
        index = (WEB / "index.html").read_text(encoding="utf-8")
        self.assertIn("site.name", [m.group(2) for m in DATA_T.finditer(index)])


if __name__ == "__main__":
    unittest.main()
