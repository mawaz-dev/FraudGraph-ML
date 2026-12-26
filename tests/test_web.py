import json
import threading
import unittest
from urllib.request import urlopen
from urllib.error import HTTPError
from fraudgraph.web import make_server

class WebTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=make_server(0)
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True)
        cls.thread.start()
        cls.url=f"http://127.0.0.1:{cls.server.server_port}"
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()
    def test_page_and_assets(self):
        for path,kind in [("/","text/html"),("/app.js","text/javascript"),("/style.css","text/css")]:
            with urlopen(self.url+path) as r:
                self.assertEqual(r.status,200)
                self.assertIn(kind,r.headers["Content-Type"])
                self.assertIn("default-src 'self'",r.headers["Content-Security-Policy"])
                self.assertGreater(len(r.read()),500)
    def test_api(self):
        with urlopen(self.url+"/api/cases") as r:
            self.assertEqual(r.headers["Cache-Control"],"no-store")
            data=json.load(r)
        self.assertEqual(len(data["cases"]),240)
        self.assertIn("Synthetic research only",data["disclaimer"])
    def test_reject_other_routes(self):
        for path in ["/missing","/fraudgraph/data.py","/../README.md"]:
            with self.assertRaises(HTTPError) as e: urlopen(self.url+path)
            self.assertEqual(e.exception.code,404)
    def test_loopback_only(self):
        self.assertEqual(self.server.server_address[0],"127.0.0.1")
