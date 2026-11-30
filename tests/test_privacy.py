"""Guard for the promise "no cookies, no banner" (SPEC section 10), by a static scan of the public site's source
(web/index.html, web/js/**, web/css/**, not web/dev/):

* the site's own code never sets a cookie, and uses no sessionStorage, IndexedDB, Cache API or service worker;
* it writes only the localStorage keys listed in docs/DATA_CONTRACTS.md;
* it contacts no other host: every request it makes is relative to the site (Vercel's analytics script included);
* the analytics script (web/js/app/analytics.js) is added only behind its host guard and the GPC / Do Not Track guard;
* the only analytics service named in the site and the tests is Vercel's;
* the help panel links the public repository and no source zip.
"""

import re
import unittest

from test_interface_language import ROOT, WEB, code_lines, site_files

ANALYTICS = WEB / "js" / "app" / "analytics.js"

# Every localStorage key the site writes (docs/DATA_CONTRACTS.md, "Visit statistics and what the browser stores").
LOCAL_STORAGE_KEYS = {
    "nordest.recentLenses",     # the lenses in the dock's quick slots (ui/lenses.js)
    "cityview.legendOpen",      # City View legend folded or open (ext/cityView/index.js)
    "advisors.explorer.v2",     # the Explorer's level, columns and scatter axes (ext/advisors/views/explorer.js)
}


def code(path):
    return "\n".join(line for _, line in code_lines(path))


class NoCookiesTest(unittest.TestCase):
    def test_no_cookie_set_by_the_site(self):
        found = [f"{p.relative_to(WEB)}: {m.group(0)}" for p in site_files()
                 for m in re.finditer(r"document\s*\.\s*cookie|cookieStore|Set-Cookie", code(p))]
        self.assertEqual(found, [], "the site sets a cookie:\n" + "\n".join(found))

    def test_no_session_storage_or_indexeddb(self):
        found = [f"{p.relative_to(WEB)}: {m.group(0)}" for p in site_files()
                 for m in re.finditer(r"sessionStorage|indexedDB|caches\.open|serviceWorker", code(p))]
        self.assertEqual(found, [], "browser storage beyond the listed localStorage keys:\n" + "\n".join(found))

    def test_local_storage_keys_are_the_listed_ones(self):
        keys, unknown = set(), []
        for p in site_files():
            text = code(p)
            if "localStorage" not in text:
                continue
            consts = dict(re.findall(r"""const\s+([A-Z_]+)\s*=\s*["']([^"']+)["']""", text))
            for m in re.finditer(r"localStorage\.setItem\(\s*([^,]+),", text):
                arg = m.group(1).strip()
                lit = re.fullmatch(r"""["']([^"']+)["']""", arg)
                key = lit.group(1) if lit else consts.get(arg)
                if key is None:
                    unknown.append(f"{p.relative_to(WEB)}: setItem({arg}, …)")
                else:
                    keys.add(key)
        self.assertEqual(unknown, [], "localStorage keys that the scan cannot read:\n" + "\n".join(unknown))
        self.assertEqual(keys, LOCAL_STORAGE_KEYS)


class NoThirdPartyTest(unittest.TestCase):
    def test_requests_are_relative(self):
        """fetch(), import() and script/link/img sources in code are relative: no other host is contacted.
        (Absolute URLs in the site are links the visitor clicks, and the <head>'s canonical and preview addresses.)"""
        found = []
        pat = re.compile(r"""(?:fetch|import)\(\s*[`"']https?:|\.src\s*=\s*[`"']https?:|<(?:script|img|link)[^>]*(?:src|href)=["']https?:""")
        for p in site_files():
            for n, line in code_lines(p):
                if pat.search(line) and 'rel="canonical"' not in line:
                    found.append(f"{p.relative_to(WEB)}:{n}: {line.strip()[:120]}")
        self.assertEqual(found, [], "requests to another host:\n" + "\n".join(found))


class AnalyticsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = ANALYTICS.read_text(encoding="utf-8")

    def test_same_origin_script(self):
        self.assertIn('const SCRIPT = "/_vercel/insights/script.js";', self.src)
        self.assertNotRegex(code(ANALYTICS), r"https?://")

    def test_guards(self):
        self.assertRegex(self.src, r"export const ANALYTICS_ON = (true|false);")
        self.assertIn("nordest\\.virtualux\\.it", self.src)
        guard = re.search(r"export function analyticsActive\(\) \{(.*?)\n\}", self.src, re.S)
        self.assertTrue(guard, "analyticsActive() not found")
        for part in ("ANALYTICS_ON", 'location.protocol === "https:"', "ANALYTICS_HOSTS.some", "!blockedByBrowser()"):
            self.assertIn(part, guard.group(1))
        self.assertIn("globalPrivacyControl", self.src)
        self.assertIn("doNotTrack", self.src)
        init = re.search(r"export function initAnalytics\(\) \{(.*?)\n\}", self.src, re.S).group(1)
        self.assertRegex(init, r"^\s*if \(started \|\| !analyticsActive\(\)\) return;")
        # the script element is created in one place only
        self.assertEqual(len(re.findall(r'createElement\("script"\)', self.src)), 1)

    def test_hosts(self):
        js = re.search(r"export const ANALYTICS_HOSTS = (\[.*?\]);", self.src).group(1)
        hosts = [re.compile(p) for p in re.findall(r"/(\^.*?\$)/", js)]
        ok = ["nordest.virtualux.it", "nordestciv.vercel.app", "nordestciv-git-main-virtualux.vercel.app",
              "nordestciv-web.vercel.app"]
        no = ["localhost", "127.0.0.1", "example.com", "nordest.virtualux.it.evil.com", "other.vercel.app",
              "x.nordest.virtualux.it"]
        for h in ok:
            self.assertTrue(any(r.search(h) for r in hosts), h)
        for h in no:
            self.assertFalse(any(r.search(h) for r in hosts), h)

    def test_only_vercel_analytics(self):
        """No other analytics service is named in the site or the tests (this file names them only in the pattern)."""
        pat = re.compile("|".join(["post" + "hog", "google" + "-?analytics", "gtag\\(", "plau" + "sible", "mat" + "omo"]), re.I)
        files = list(site_files()) + sorted((ROOT / "tests").glob("*.py"))
        found = [str(p) for p in files if pat.search(p.read_text(encoding="utf-8"))]
        self.assertEqual(found, [])

    def test_repository_link_not_a_zip(self):
        strings = (WEB / "js" / "strings.js").read_text(encoding="utf-8")
        self.assertIn('sourceUrl: "https://github.com/aquiladellanotte/nordestciv"', strings)
        self.assertNotIn("sourceZip", strings)
        self.assertNotRegex(strings, r"-source\.zip")
        self.assertIn("Andrej Karpathy (licenza MIT)", strings)


if __name__ == "__main__":
    unittest.main()
