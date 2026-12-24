import json, tempfile, threading, unittest
from pathlib import Path
from http.server import ThreadingHTTPServer
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from brain.core.orchestrator import Brain
from server.local_api import EvolveHandler

class ApiIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.brain=Brain(Path(cls.tmp.name))
        EvolveHandler.brain=cls.brain
        EvolveHandler.token="test-token-for-unit-tests"
        EvolveHandler.max_bytes=100000
        cls.server=ThreadingHTTPServer(("127.0.0.1",0),EvolveHandler)
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True)
        cls.thread.start()
        cls.base="http://127.0.0.1:"+str(cls.server.server_address[1])
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); cls.tmp.cleanup()
    def call(self,path,method="GET",body=None,token="test-token-for-unit-tests"):
        headers={}
        if token: headers["Authorization"]="Bearer "+token
        data=None
        if body is not None:
            data=json.dumps(body).encode()
            headers["Content-Type"]="application/json"
        req=Request(self.base+path,data=data,headers=headers,method=method)
        with urlopen(req,timeout=4) as r:
            return r.status,json.loads(r.read().decode())
    def test_health_public(self):
        code,data=self.call("/health",token=None)
        self.assertEqual(code,200); self.assertTrue(data["ok"]); self.assertEqual(data["version"],"0.5.0")
    def test_auth_required(self):
        with self.assertRaises(HTTPError):
            self.call("/status",token=None)
    def test_status_authenticated(self):
        code,data=self.call("/status")
        self.assertEqual(code,200); self.assertEqual(data["version"],"0.5.0")
    def test_chat_endpoint(self):
        code,data=self.call("/chat","POST",{"message":"سلام"})
        self.assertEqual(code,200); self.assertTrue(data["reply"])
    def test_document_endpoint(self):
        code,data=self.call("/documents","POST",{"filename":"guide.md","content":"یادداشت آزمایشی"})
        self.assertEqual(code,201); self.assertEqual(data["status"],"pending_human_review")
    def test_favicon_no_content(self):
        req=Request(self.base+"/favicon.ico")
        with urlopen(req,timeout=4) as r: self.assertEqual(r.status,204)

if __name__=="__main__": unittest.main()
