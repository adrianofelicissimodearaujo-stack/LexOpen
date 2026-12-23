import io
import json
import os
import unittest
from unittest.mock import Mock, patch
import lexopen as lx

N = "0000001-05.2099.8.05.0000"
D = "00000010520998050000"


def search_result(*records):
    return {
        "timed_out": False,
        "_shards": {"total": 2, "successful": 2, "failed": 0},
        "hits": {"total": {"value": len(records), "relation": "eq"}, "hits": list(records)},
    }


@patch.dict(os.environ, DATAJUD_KEY="example", OPENAI_API_KEY="example", OPENAI_MODEL="test")
class Tests(unittest.TestCase):
    def test_format(self):
        self.assertEqual(lx.normalize(N), D)

    def test_modulo(self):
        self.assertEqual(int(D[:7] + D[9:] + D[7:9]) % 97, 1)
        self.assertEqual(lx.normalize(D), D)

    def test_every_possible_check_digit(self):
        # Fixed fictitious five-part bodies; verify the modulo invariant
        # independently of the implementation's check-digit formula.
        for body in ("000000120998050000", "000004220998050001",
                     "999999920998059999"):
            accepted = []
            for dv in range(100):
                number = body[:7] + f"{dv:02d}" + body[7:]
                if int(body + f"{dv:02d}") % 97 == 1 and 2 <= dv <= 98:
                    accepted.append(number)
                    self.assertEqual(lx.normalize(number), number)
                else:
                    with self.assertRaises(ValueError):
                        lx.normalize(number)
            self.assertEqual(len(accepted), 1)

    def test_formatted_and_compact_index_equivalence(self):
        lines = [f"Publicação fictícia: {N} e {D}", "", D,
                 f"DV inválido: {N.replace('-05', '-00')}"]
        self.assertEqual(lx.index(lines),
                         {"processos": {D: [1, 3]}, "linhas_com_dv_invalido": [4]})

    def test_invalid_cnj_never_calls_network(self):
        fake = Mock()
        for bad in (D[:-1], N.replace("-", "."), "０" + D[1:],
                    N.replace("-05", "-00")):
            with self.assertRaises(ValueError):
                lx.datajud(bad, fake)
        fake.assert_not_called()

    def test_invalid(self):
        for bad in [N.replace("-05", "-06"), N.replace("-", "."), D[1:], "A"+D, "０"+D[1:]]:
            with self.assertRaises(ValueError):
                lx.normalize(bad)

    def test_index(self):
        self.assertEqual(lx.index([N+" "+D, "texto", D, N.replace("-05", "-00")]),
                         {"processos": {D: [1, 3]}, "linhas_com_dv_invalido": [4]})

    def test_mask_numeric_email(self):
        for address in ("00000000000@example.org", "contato+00000000000@example.org",
                        f"{D}@example.org", f"{N}@example.org",
                        "contato@00000000000.example.org"):
            with self.subTest(address=address):
                self.assertEqual(lx.mask(address), "[EMAIL]")

    def test_mask_email_next_to_other_identifiers(self):
        text = f"Contato: <teste+{D}@example.org>, 000.000.000-00 e {N}."
        expected = "Contato: <[EMAIL]>, [CPF/TELEFONE] e [CNJ]."
        self.assertEqual(lx.mask(text), expected)

    def test_mask(self):
        for token in [N, D, "000.000.000-00", "teste@example.org", "(00) 90000-0000"]:
            self.assertNotIn(token, lx.mask(token))

    def test_international_phone(self):
        for phone in ["+55 00900000000", "+5500900000000", "+55 (00) 90000-0000",
                      "+55 00 90000 0000", "+55 0030000000"]:
            with self.subTest(phone=phone):
                self.assertEqual(lx.mask(phone), "[TELEFONE]")

    def test_phone_preserves_line_boundaries(self):
        self.assertEqual(lx.mask("00\n900000000"), "00\n900000000")

    def test_no_partial(self):
        self.assertEqual(lx.index(["0"+D])["processos"], {})

    def test_datajud_complete_with_hits(self):
        fake = Mock(return_value=search_result(
            {"_source": {"numeroProcesso": D, "movimentos": [{"codigo": 1}]}},
            {"_source": {"numeroProcesso": "other", "movimentos": [{"codigo": 2}]}}))
        self.assertEqual(lx.datajud(N, fake), [[{"codigo": 1}]])
        self.assertEqual(fake.call_args.args[2]["query"]["match"]["numeroProcesso"], D)

    def test_datajud_complete_no_hits(self):
        self.assertEqual(lx.datajud(N, Mock(return_value=search_result())), [])

    def test_datajud_match_without_movements(self):
        result = search_result({"_source": {"numeroProcesso": D, "movimentos": []}})
        self.assertEqual(lx.datajud(N, Mock(return_value=result)), [[]])

    def test_datajud_partial_search(self):
        hit = {"_source": {"numeroProcesso": D, "movimentos": [{"codigo": 1}]}}
        for flag in ({"timed_out": True}, {"terminated_early": True},
                     {"_shards": {"total": 2, "successful": 1, "failed": 1}},
                     {"_shards": {"total": 2, "successful": 1, "failed": 0}},
                     {"error": {"reason": "synthetic"}}):
            for records in ([], [hit]):
                result = {**search_result(*records), **flag}
                with self.subTest(result=result), self.assertRaisesRegex(ValueError, "DataJud"):
                    lx.datajud(N, Mock(return_value=result))

    def test_datajud_unconfirmed_or_truncated(self):
        for field in ("timed_out", "_shards"):
            result = search_result()
            del result[field]
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "DataJud"):
                lx.datajud(N, Mock(return_value=result))
        for total in ({"relation": "gte", "value": 0}, {"relation": "eq", "value": 1}, None):
            result = search_result()
            result["hits"]["total"] = total
            with self.subTest(total=total), self.assertRaisesRegex(ValueError, "DataJud"):
                lx.datajud(N, Mock(return_value=result))

    def test_datajud_bad_structure(self):
        for result in (None, {}, dict(search_result(), hits=None),
                       dict(search_result(), hits={"hits": {}}),
                       dict(search_result(), _shards=None)):
            with self.subTest(result=result), self.assertRaisesRegex(ValueError, "DataJud"):
                lx.datajud(N, Mock(return_value=result))

    def test_datajud_incomplete_record(self):
        good = {"_source": {"numeroProcesso": D, "movimentos": []}}
        for bad in (None, {}, {"_source": None}, {"_source": {}},
                    {"_source": {"numeroProcesso": " "}},
                    {"_source": {"numeroProcesso": D}},
                    {"_source": {"numeroProcesso": D, "movimentos": None}},
                    {"_source": {"numeroProcesso": D, "movimentos": "synthetic"}}):
            result = search_result(good, bad)
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "DataJud"):
                lx.datajud(N, Mock(return_value=result))

    def run_tjba(self, result):
        out, err = io.StringIO(), io.StringIO()
        with patch.object(lx, "build_opener") as factory, patch("sys.argv", ["lexopen", "tjba", N]), \
                patch("sys.stdout", out), patch("sys.stderr", err):
            transport = factory.return_value.open
            if isinstance(result, Exception):
                transport.side_effect = result
            else:
                transport.return_value = io.BytesIO(json.dumps(result).encode())
            try:
                lx.main()
            except SystemExit as exc:
                return exc.code, out.getvalue(), err.getvalue()
        return 0, out.getvalue(), err.getvalue()

    def test_tjba_cli_complete(self):
        hit = {"_source": {"numeroProcesso": D, "movimentos": [{"codigo": 1}]}}
        code, out, err = self.run_tjba(search_result(hit))
        self.assertEqual((code, json.loads(out), err), (0, [[{"codigo": 1}]], ""))
        empty = {"_source": {"numeroProcesso": D, "movimentos": []}}
        for result, expected in ((search_result(), []), (search_result(empty), [[]])):
            code, out, err = self.run_tjba(result)
            self.assertEqual((code, json.loads(out)), (0, expected))
            self.assertIn("inconclusiv", err)
            self.assertIn("portal", err)

    def test_tjba_cli_incomplete(self):
        hit = {"_source": {"numeroProcesso": D, "movimentos": [{"codigo": 1}]}}
        for response in (dict(search_result(hit), timed_out=True), TimeoutError(D), OSError(D)):
            with self.subTest(response=response):
                code, out, err = self.run_tjba(response)
                self.assertEqual((code, out), (1, ""))
                self.assertIn("incompleta", err)
                self.assertIn("ausência", err)
                self.assertNotIn(D, err)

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
