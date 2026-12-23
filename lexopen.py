"""LexOpen 0.1.0 — Brazilian court number and notice utilities."""
import argparse
import json
import os
import re
import sys
from http.client import HTTPException
from urllib.request import Request, build_opener, HTTPRedirectHandler

NUMBER = re.compile(r"(?<!\d)(?:[0-9]{20}|[0-9]{7}-[0-9]{2}\.[0-9]{4}\.[0-9]\.[0-9]{2}\.[0-9]{4})(?!\d)")
MASKS = [
    # Mask the whole address before numeric patterns can split it.
    (re.compile(r"[\w.+-]+@[\w.-]+\.\w+"), "[EMAIL]"),
    (NUMBER, "[CNJ]"),
    (re.compile(r"\+55[ \t]*\(?[0-9]{2}\)?[ \t]*9?[0-9]{4}[- ]?[0-9]{4}(?!\d)"), "[TELEFONE]"),
    (re.compile(r"(?<!\d)[0-9]{3}\.?[0-9]{3}\.?[0-9]{3}-?[0-9]{2}(?!\d)"), "[CPF/TELEFONE]"),
    (re.compile(r"(?<!\d)\(?[0-9]{2}\)?[ \t]*9?[0-9]{4}[- ]?[0-9]{4}(?!\d)"), "[TELEFONE]"),
]


def normalize(value):
    """Check syntax and canonical check digits, preserving leading zeroes."""
    if not NUMBER.fullmatch(value):
        raise ValueError("Formato CNJ inválido")
    digits = re.sub(r"\D", "", value)
    expected = 98 - int(digits[:7] + digits[9:] + "00") % 97
    if int(digits[7:9]) != expected:
        raise ValueError("Dígito verificador inválido")
    return digits


def mask(text):
    for pattern, label in MASKS:
        text = pattern.sub(label, text)
    return text


def index(lines):
    """Map validated numbers to unique input line numbers without copying notices."""
    groups = {}
    rejected = []
    for line_no, line in enumerate(lines, 1):
        for match in NUMBER.finditer(line):
            try:
                key = normalize(match.group())
            except ValueError:
                rejected.append(line_no)
                continue
            groups.setdefault(key, set()).add(line_no)
    return {"processos": {k: sorted(v) for k, v in groups.items()},
            "linhas_com_dv_invalido": sorted(set(rejected))}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def post(url, auth, payload):
    req = Request(url, data=json.dumps(payload).encode(),
                  headers={"Authorization": auth, "Content-Type": "application/json"})
    with build_opener(NoRedirect).open(req, timeout=25) as response:
        return json.load(response)


DATAJUD_INCOMPLETE = (
    "Consulta incompleta no DataJud. Não conclua ausência de movimentos. "
    "Confira o portal do TJBA."
)


def datajud(value, send=post):
    digits = normalize(value)
    if digits[13:16] != "805":
        raise ValueError("Consulta disponível apenas para o TJBA")
    try:
        result = send("https://api-publica.datajud.cnj.jus.br/api_publica_tjba/_search",
                      "APIKey " + os.environ["DATAJUD_KEY"],
                      {"query": {"match": {"numeroProcesso": digits}},
                       "_source": ["numeroProcesso", "movimentos"]})
    except (OSError, HTTPException, ValueError):
        raise ValueError(DATAJUD_INCOMPLETE) from None
    return _datajud_movements(result, digits)


def _complete_hits(result):
    """Require a successful search and a full page before consuming any hit."""
    if (not isinstance(result, dict) or "error" in result
            or result.get("timed_out") is not False
            or result.get("terminated_early", False) is not False):
        raise ValueError(DATAJUD_INCOMPLETE)
    shards = result.get("_shards")
    if (not isinstance(shards, dict)
            or any(type(shards.get(k)) is not int for k in ("total", "successful", "failed"))
            or shards["total"] < 1 or shards["successful"] != shards["total"]
            or shards["failed"] != 0):
        raise ValueError(DATAJUD_INCOMPLETE)
    hits = result.get("hits")
    if not isinstance(hits, dict) or not isinstance(hits.get("hits"), list):
        raise ValueError(DATAJUD_INCOMPLETE)
    total = hits.get("total")
    if isinstance(total, dict) and total.get("relation") == "eq":
        total = total.get("value")
    if type(total) is not int or total != len(hits["hits"]):
        raise ValueError(DATAJUD_INCOMPLETE)
    return hits["hits"]


def _datajud_movements(result, digits):
    matches = []
    for hit in _complete_hits(result):
        source = hit.get("_source") if isinstance(hit, dict) else None
        if not isinstance(source, dict) or not isinstance(source.get("numeroProcesso"), str):
            raise ValueError(DATAJUD_INCOMPLETE)
        if not source["numeroProcesso"].strip():
            raise ValueError(DATAJUD_INCOMPLETE)
        if source["numeroProcesso"] != digits:
            continue
        movements = source.get("movimentos")
        if not isinstance(movements, list):
            raise ValueError(DATAJUD_INCOMPLETE)
        matches.append(movements)
    return matches


def test_ideas(send=post):
    """Only send a fixed development prompt. Never read user files."""
    result = send("https://api.openai.com/v1/responses",
                  "Bearer " + os.environ["OPENAI_API_KEY"],
                  {"model": os.environ["OPENAI_MODEL"], "store": False,
                   "max_output_tokens": 600,
                   "input": "Suggest three synthetic unit tests for a Python Brazilian CNJ "
                            "modulo 97 validator. Cover leading zeroes and malformed punctuation."})
    answers = [item["text"] for block in result["output"]
               for item in block.get("content", []) if item.get("type") == "output_text"]
    if not answers:
        raise ValueError("Resposta sem texto")
    return "\n".join(answers)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("validar", "tjba"):
        commands.add_parser(name).add_argument("numero")
    for name in ("mascarar", "indexar", "sugerir-testes"):
        commands.add_parser(name)
    args = parser.parse_args()
    actions = {"validar": lambda: normalize(args.numero),
               "tjba": lambda: datajud(args.numero),
               "indexar": lambda: index(sys.stdin),
               "mascarar": lambda: mask(sys.stdin.read()),
               "sugerir-testes": test_ideas}
    try:
        result = actions[args.command]()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, str(exc) + "\n" if type(exc) is ValueError else
                    "Verifique as variáveis de ambiente, a rede e a resposta da API.\n")
    if args.command == "tjba" and not any(result):
        print("Resultado inconclusivo. Confira o portal do TJBA.", file=sys.stderr)
    print(result if isinstance(result, str) else json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
