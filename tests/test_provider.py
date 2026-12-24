import unittest
from brain.models.provider import LocalModelProvider, ModelError

class ProviderTests(unittest.TestCase):
    def test_disabled(self):
        self.assertFalse(LocalModelProvider({"enabled":False}).enabled())
    def test_bad_scheme(self):
        p=LocalModelProvider({"base_url":"file:///tmp"})
        with self.assertRaises(ModelError): p.list_models()
    def test_remote_plain_http_blocked(self):
        p=LocalModelProvider({"base_url":"http://example.com:8080"})
        with self.assertRaises(ModelError): p.list_models()
    def test_local_provider_config(self):
        p=LocalModelProvider({"enabled":True,"provider":"llama_cpp",
                              "base_url":"http://127.0.0.1:8080","model":"local"})
        self.assertTrue(p.enabled())

if __name__=="__main__": unittest.main()
