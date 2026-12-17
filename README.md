# LexOpen · 0.1.0

[![Testes unitários](https://github.com/adrianofelicissimodearaujo-stack/LexOpen/actions/workflows/tests.yml/badge.svg?branch=main&event=push)](https://github.com/adrianofelicissimodearaujo-stack/LexOpen/actions/workflows/tests.yml)

Ferramentas de linha de comando para quem recebe publicações judiciais brasileiras em texto. Use Python 3.10+ sem instalar dependências. [English guide](#english-guide)

## Experimente sem conta nem chave

Baixe o ZIP pelo botão **Code**, extraia e abra o terminal na pasta que contém lexopen.py. No Windows, se necessário, substitua python por py. O número abaixo é fictício.

```sh
python lexopen.py validar 0000001-05.2099.8.05.0000
echo 0000001-05.2099.8.05.0000 | python lexopen.py indexar
echo teste@example.org | python lexopen.py mascarar
python -m unittest -v
```

- **validar** confere o formato completo ou 20 dígitos e o verificador módulo 97 da [Resolução CNJ 65, Anexo VIII](https://atos.cnj.jus.br/files/resolucao_65_16122008_04032013165912.pdf). Devolve 00000010520998050000. Não comprova existência, ano ou unidade judicial.
- **indexar** lê a entrada padrão e agrupa linhas por número, a partir de 1. No PowerShell, use `Get-Content avisos.txt | python lexopen.py indexar`. O resultado contém números de processos. A lista de erros cobre somente candidatos completos com verificador incorreto. Confira o original antes de tomar decisões.
- **mascarar** lê texto da mesma forma e substitui padrões de CNJ, CPF, telefone e e-mail. Pode omitir ou confundir identificadores. Nomes, endereços e contexto podem permanecer. O resultado não garante anonimato. Mantenha os arquivos e as saídas em ambiente privado.

## Integrações opcionais

Somente os dois comandos abaixo acessam a rede. Configure as variáveis no ambiente local. Não publique chaves, prints ou dados reais.

| Comando | Configuração e efeito |
| --- | --- |
| python lexopen.py tjba NUMERO | DATAJUD_KEY com a [chave pública do CNJ](https://datajud-wiki.cnj.jus.br/api-publica/acesso/), sem o prefixo APIKey. Envia o número ao [DataJud](https://datajud-wiki.cnj.jus.br/api-publica/endpoints/) para consultar movimentações públicas do TJBA. Uma lista vazia é inconclusiva. |
| python lexopen.py sugerir-testes | OPENAI_API_KEY e OPENAI_MODEL compatível com a [Responses API](https://developers.openai.com/api/reference/resources/responses/methods/create). Pode gerar custos. Envia apenas uma instrução fixa sobre testes sintéticos. Revise as sugestões antes de usá-las. |

As integrações foram testadas com respostas simuladas. Não há cálculo de prazo, protocolo ou consulta ao inteiro teor.

## English guide

LexOpen checks the format and check digits of Brazilian court numbers. Run the examples above from the extracted directory using Python 3.10+ and its standard library. The first three commands work offline. **indexar** groups matching lines by case number. **mascarar** performs partial pattern masking only. Treat all results as sensitive. **tjba** sends a case number to the public CNJ endpoint using DATAJUD_KEY. **sugerir-testes** uses OPENAI_API_KEY and OPENAI_MODEL to request test ideas from a fixed prompt and may incur charges. Both integrations use mocks in the test suite.

## Como contribuir / Contributing

Abra uma issue com entrada fictícia, resultado esperado e versão do Python. Para correções, inclua um teste de regressão. Nunca envie documentos judiciais, dados pessoais ou credenciais.

Please submit synthetic examples only, include a regression test for fixes and run the test command above before opening a pull request. Contributions are welcome under the [MIT license](LICENSE).
