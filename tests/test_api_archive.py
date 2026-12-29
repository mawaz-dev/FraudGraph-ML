import json
import tempfile
from pathlib import Path
from threading import Thread
from http.client import HTTPConnection
import unittest
from fraudgraph.data import generate
from fraudgraph.storage import import_stream, digest
from fraudgraph.communities import community_report
from fraudgraph.web import make_server

class ArchiveApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.rows=generate(300,30,42)
        cls.db=Path(cls.tmp.name)/"archive.db"
        import_stream(cls.db,cls.rows)
        cls.server=make_server(0,database=cls.db)
        cls.thread=Thread(target=cls.server.serve_forever,daemon=True); cls.thread.start()
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); cls.thread.join(); cls.tmp.cleanup()
    def request(self,path,method="GET",headers=None):
        conn=HTTPConnection("127.0.0.1",self.server.server_port,timeout=5)
        try:
            conn.request(method,path,headers=headers or {})
            r=conn.getresponse()
            return r.status,json.loads(r.read())
        finally: conn.close()
    def test_source_and_casebook_match_archive(self):
        status,source=self.request("/api/source")
        self.assertEqual(status,200)
        self.assertEqual(source["sha256"],digest(self.rows))
        self.assertEqual(source["rows"],300)
        self.assertEqual(source["source"],"archive")
        self.assertEqual(len(self.request("/api/cases")[1]["cases"]),60)
    def test_historical_parity(self):
        for cutoff,window in ((0,1),(self.rows[-1].minute,1440),(100,50)):
            status,data=self.request(f"/api/communities?cutoff={cutoff}&window={window}")
            self.assertEqual(status,200)
            self.assertEqual(data,community_report(self.rows,cutoff,window))
    def test_invalid_parameters(self):
        for query in ("cutoff=-1","window=0","window=10081","window=2&window=3","x=1",
                      "cutoff=99999999999","window=%FF","window=1&","window="):
            with self.subTest(query=query): self.assertEqual(self.request("/api/communities?"+query)[0],400)
        self.assertEqual(self.request("/api/cases?x=1")[0],400)
    def test_host_and_read_only(self):
        self.assertEqual(self.request("/api/source",headers={"Host":"example.org"})[0],403)
        for method in ("POST","PUT","DELETE","PATCH"):
            self.assertEqual(self.request("/api/communities",method)[0],405)
