"""Guard for the promise "no cookies, no banner" (SPEC section 10), by a static scan of the public site's source
(web/index.html, web/js/**, not web/dev/):

* the site's own code never sets a cookie;
* the site's own code writes only the localStorage keys listed in docs/DATA_CONTRACTS.md, and nothing to
  sessionStorage or IndexedDB;
* the PostHog start-up in web/js/app/analytics.js keeps its no-storage options, does nothing while no key is set,
  loads the library only from PostHog's EU host, and is the only place that names posthog;
* the help panel links the public repository and no source zip.
"""

import re
import unittest
from pathlib import Path

from test_interface_language import WEB, code_lines, site_files

ANALYTICS = WEB / "js" / "app" / "analytics.js"

# Every localStorage key the site writes (docs/DATA_CONTRACTS.md, "Visit statistics and what the browser stores").
LOCAL_STORAGE_KEYS = {
    "nordest.recentLenses",     # the lenses in the dock's quick slots (ui/lenses.js)
    "cityview.legendOpen",      # City View legend folded or open (ext/cityView/index.js)
    "advisors.explorer.v2",     # the Explorer's level, columns and scatter axes (ext/advisors/views/explorer.js)
}

# The options that keep PostHog from storing anything on the device, as they must appear in POSTHOG_CONFIG.
NO_STORAGE = {
    "cookieless_mode": '"always"',
    "persistence": '"memory"',
    "disable_persistence": "true",
    "person_profiles": '"never"',
    "autocapture": "false",
    "capture_pageview": "false",
    "disable_session_recording": "true",
    "disable_surveys": "true",
    "advanced_disable_flags": "true",
    "disable_external_dependency_loading": "true",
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


class AnalyticsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = ANALYTICS.read_text(encoding="utf-8")
        m = re.search(r"export const POSTHOG_CONFIG = \{(.*?)\n\};", cls.src, re.S)
        cls.config = m.group(1) if m else ""

    def test_no_storage_options(self):
        self.assertTrue(self.config, "POSTHOG_CONFIG not found in app/analytics.js")
        for opt, value in NO_STORAGE.items():
            self.assertRegex(self.config, rf"\n\s*{opt}:\s*{re.escape(value)},", f"PostHog option {opt}: {value} lost")
        # the init call passes this object, not a copy with other storage settings
        self.assertRegex(self.src, r"lib\.init\(POSTHOG_KEY,\s*\{\s*\.\.\.POSTHOG_CONFIG,")
        tail = self.src[self.src.index("lib.init(POSTHOG_KEY"):]
        for opt in ("persistence", "cookieless_mode", "disable_persistence", "autocapture"):
            self.assertNotRegex(tail.split("});")[0], rf"\b{opt}\s*:", f"init overrides {opt}")

    def test_off_without_a_key(self):
        self.assertRegex(self.src, r'export const POSTHOG_KEY = "[^"]*";')
        self.assertRegex(self.src, r"if \(started \|\| !POSTHOG_KEY \|\| isLocal\(\) \|\| blockedByBrowser\(\)\) return;")
        self.assertIn("globalPrivacyControl", self.src)
        self.assertIn("doNotTrack", self.src)

    def test_eu_host_only(self):
        self.assertIn('export const POSTHOG_HOST = "https://eu.i.posthog.com";', self.src)
        self.assertNotIn("us.i.posthog.com", self.src)

    def test_only_the_analytics_module_names_posthog(self):
        others = [str(p.relative_to(WEB)) for p in site_files()
                  if p != ANALYTICS and re.search(r"posthog", code(p), re.I)]
        self.assertEqual(others, [])

    def test_repository_link_not_a_zip(self):
        strings = (WEB / "js" / "strings.js").read_text(encoding="utf-8")
        self.assertIn('sourceUrl: "https://github.com/aquiladellanotte/nordestciv"', strings)
        self.assertNotIn("sourceZip", strings)
        self.assertNotRegex(strings, r"-source\.zip")
        self.assertIn("Andrej Karpathy (licenza MIT)", strings)


if __name__ == "__main__":
    unittest.main()
