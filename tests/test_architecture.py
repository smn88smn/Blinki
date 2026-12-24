import unittest
from brain.neural.architecture import DecoderConfig

class ArchitectureTests(unittest.TestCase):
    def test_valid_config(self):
        c=DecoderConfig(); c.validate()
        self.assertEqual(c.hidden_size,768)
    def test_parameter_budget(self):
        n=DecoderConfig().parameter_count()
        self.assertGreater(n,90_000_000)
        self.assertLess(n,110_000_000)
    def test_invalid_head_divisibility(self):
        with self.assertRaises(ValueError):
            DecoderConfig(hidden_size=770,attention_heads=12).parameter_count()
    def test_report_is_honest(self):
        r=DecoderConfig().report()
        self.assertFalse(r["weights_allocated"])
        self.assertFalse(r["weights_trained"])

if __name__=="__main__": unittest.main()
