import os
import unittest
from unittest.mock import Mock, patch
import lexopen as lx

N = "0000001-05.2099.8.05.0000"
D = "00000010520998050000"


@patch.dict(os.environ, DATAJUD_KEY="example", OPENAI_API_KEY="example", OPENAI_MODEL="test")
class Tests(unittest.TestCase):
    def test_format(self):
        self.assertEqual(lx.normalize(N), D)

    def test_modulo(self):
        self.assertEqual(int(D[:7] + D[9:] + D[7:9]) % 97, 1)
        self.assertEqual(lx.normalize(D), D)

    def test_invalid(self):
        for bad in [N.replace("-05", "-06"), N.replace("-", "."), D[1:], "A"+D, "０"+D[1:]]:
            with self.assertRaises(ValueError):
                lx.normalize(bad)

    def test_index(self):
        self.assertEqual(lx.index([N+" "+D, "texto", D, N.replace("-05", "-00")]),
                         {"processos": {D: [1, 3]}, "linhas_com_dv_invalido": [4]})

    def test_mask(self):
        for token in [N, D, "000.000.000-00", "teste@example.org", "(00) 90000-0000"]:
            self.assertNotIn(token, lx.mask(token))

    def test_no_partial(self):
        self.assertEqual(lx.index(["0"+D])["processos"], {})

    def test_datajud(self):
        fake = Mock(return_value={"hits": {"hits": [
            {"_source": {"numeroProcesso": D, "movimentos": [1]}},
            {"_source": {"numeroProcesso": "other", "movimentos": [2]}}]}})
        self.assertEqual(lx.datajud(N, fake), [[1]])
        self.assertEqual(fake.call_args.args[2]["query"]["match"]["numeroProcesso"], D)

    def test_no_send(self):
        fake = Mock()
        with self.assertRaises(ValueError):
            lx.datajud("invalid", fake)
        fake.assert_not_called()

    def test_developer_prompt(self):
        fake = Mock(return_value={"output": [{"content": [{"type": "output_text", "text": "ok"}]}]})
        self.assertEqual(lx.test_ideas(fake), "ok")
        self.assertFalse(fake.call_args.args[2]["store"])
        self.assertNotIn(D, str(fake.call_args.args[2]))


if __name__ == "__main__":
    unittest.main()
