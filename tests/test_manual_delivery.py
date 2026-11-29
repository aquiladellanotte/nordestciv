"""Hand-delivered files (core.fetch.adopt_manual, Source.download_or_manual): the copy is adopted only when the
download fails, its manifest entry says it was delivered by hand, --offline never asks the network, a missing file
says where to put it, and sources.json carries the delivery record."""

import hashlib
import http.server
import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from pipeline.build import catalog
from pipeline.core import fetch
from pipeline.core.source import Source, SourceInfo

BODY = b"<query><row><id_number>1</id_number></row></query>"


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        body, code = (BODY, 200) if self.path == "/ok" else (b"<html>Just a moment...</html>", 403)
        if self.path == "/html":
            code = 200
        self.send_response(code)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class Demo(Source):
    info = SourceInfo(id="demo_manual", title="t", publisher="p", homepage="h", license="l", description="d")


def is_query(path):
    if not path.read_bytes().startswith(b"<query>"):
        raise ValueError("not the list")


class ManualDeliveryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for p in (mock.patch.object(fetch, "RAW", self.root / "raw"), mock.patch.object(fetch, "MANUAL", self.root / "manual"),
                  mock.patch("pipeline.core.source.RAW", self.root / "raw"), mock.patch.object(fetch, "BACKOFF", 0),
                  mock.patch.object(fetch, "OFFLINE", False)):
            p.start()
            self.addCleanup(p.stop)
        self.src = Demo()

    def deliver(self, data=b"<query><row><id_number>7</id_number></row></query>"):
        d = self.root / "manual" / "demo_manual"
        d.mkdir(parents=True, exist_ok=True)
        (d / "list.xml").write_bytes(data)
        return data

    def get(self, path, **kw):
        return self.src.download_or_manual(self.base + path, "list.xml", delivered="2026-11-29",
                                           delivered_by="delivered by the project owner", note="presumed address", **kw)

    def test_a_working_download_is_an_ordinary_download(self):
        self.deliver()
        path = self.get("/ok", validate=is_query)
        self.assertEqual(path.read_bytes(), BODY)
        self.assertNotIn("delivery", fetch.read_manifest("demo_manual")["list.xml"])

    def test_refused_download_adopts_the_hand_delivered_copy(self):
        data = self.deliver()
        path = self.get("/forbidden")
        self.assertEqual(path.read_bytes(), data)
        e = fetch.read_manifest("demo_manual")["list.xml"]
        self.assertEqual((e["sha256"], e["bytes"], e["retrieved"], e["url"]),
                         (hashlib.sha256(data).hexdigest(), len(data), "2026-11-29", self.base + "/forbidden"))
        d = e["delivery"]
        self.assertEqual((d["how"], d["by"], d["delivered"], d["url_verified"], d["note"], d["manual_file"]),
                         ("by hand", "delivered by the project owner", "2026-11-29", False, "presumed address",
                          "data/manual/demo_manual/list.xml"))
        self.assertTrue(d["adopted"])

    def test_a_200_that_is_not_the_file_is_discarded(self):
        data = self.deliver()
        path = self.get("/html", validate=is_query)
        self.assertEqual(path.read_bytes(), data)
        self.assertIn("delivery", fetch.read_manifest("demo_manual")["list.xml"])

    def test_offline_never_asks_the_network(self):
        data = self.deliver()
        with mock.patch.object(fetch, "OFFLINE", True), mock.patch.object(fetch, "download",
                                                                         side_effect=AssertionError("network")):
            self.assertEqual(self.get("/ok").read_bytes(), data)  # adopted locally
            self.assertEqual(self.get("/ok").read_bytes(), data)  # then reused from data/raw

    def test_missing_file_says_where_to_put_it(self):
        with self.assertRaises(fetch.ManualFileMissing) as cm:
            self.get("/forbidden")
        self.assertIn(str(self.root / "manual" / "demo_manual" / "list.xml"), str(cm.exception))
        self.assertFalse((self.root / "raw" / "demo_manual" / "list.xml").exists())

    def test_catalog_carries_the_delivery_record(self):
        self.deliver()
        self.get("/forbidden")
        written = {}
        with mock.patch.object(catalog, "SOURCES", [self.src]), \
                mock.patch.object(catalog, "read_manifest", fetch.read_manifest), \
                mock.patch.object(catalog, "load_interim_payload", side_effect=FileNotFoundError), \
                mock.patch.object(catalog, "write_web", lambda name, doc: written.update({name: doc})):
            catalog.build()
        f, = written["sources.json"][0]["files"]
        self.assertEqual((f["delivery"]["how"], f["delivery"]["url_verified"]), ("by hand", False))


if __name__ == "__main__":
    unittest.main()
