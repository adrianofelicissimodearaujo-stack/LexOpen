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
- **mascarar** lê texto da mesma forma e substitui padrões de CNJ, CPF, telefone e e-mail. O comando mascara e-mails antes dos números e reconhece telefones com +55 sem juntar dígitos de linhas diferentes. Pode omitir ou confundir identificadores. Nomes, endereços e contexto podem permanecer. O resultado não garante anonimato. Mantenha os arquivos e as saídas em ambiente privado.

## Exemplo de triagem local (dados fictícios)

Crie um arquivo `avisos.txt` com as quatro linhas abaixo:

```text
Aviso A: 0000001-05.2099.8.05.0000
Aviso B: 00000010520998050000
Texto sem número
Aviso D: 0000001-00.2099.8.05.0000
```

Execute `python lexopen.py indexar < avisos.txt` no terminal (ou
`Get-Content avisos.txt | python lexopen.py indexar` no PowerShell).
O resultado agrupa as linhas 1 e 2 no mesmo número processual e
sinaliza a linha 4 para revisão humana. Esse exemplo não acessa a rede,
não consulta processos reais e não substitui a conferência da publicação.

## Integrações opcionais

Somente os dois comandos abaixo acessam a rede. Configure as variáveis no ambiente local. Não publique chaves, prints ou dados reais.

| Comando | Configuração e efeito |
| --- | --- |
| python lexopen.py tjba NUMERO | DATAJUD_KEY com a [chave pública do CNJ](https://datajud-wiki.cnj.jus.br/api-publica/acesso/), sem o prefixo APIKey. Envia o número ao [DataJud](https://datajud-wiki.cnj.jus.br/api-publica/endpoints/) para consultar movimentações públicas do TJBA. Leia os limites de uso abaixo antes de consultar. |
| python lexopen.py sugerir-testes | OPENAI_API_KEY e OPENAI_MODEL compatível com a [Responses API](https://developers.openai.com/api/reference/resources/responses/methods/create). Pode gerar custos. Envia apenas uma instrução fixa sobre testes sintéticos. Revise as sugestões antes de usá-las. |

### DataJud · leitura do resultado

**Fonte dos dados** — Conselho Nacional de Justiça (CNJ), Base Nacional de Dados do Poder Judiciário (DataJud), [API pública](https://datajud-wiki.cnj.jus.br/api-publica/). O comando `tjba` consulta um número por vez. Não há integração com CRM. Mantenha a saída em ambiente privado.

| Situação | Saída do comando | Como interpretar |
| --- | --- | --- |
| Busca completa com correspondência | Código 0, uma lista de movimentos por registro correspondente | A resposta contém apenas os metadados enviados pelo tribunal. Uma lista de movimentos vazia, como `[[]]`, é inconclusiva. |
| Busca completa sem correspondência | Código 0, `[]` e aviso no canal de erros | Resultado inconclusivo. Confira o processo no portal oficial do TJBA. |
| Tempo esgotado, falha de rede, busca parcial ou resposta incompleta | Código 1, aviso no canal de erros e nenhum JSON | Não conclua que faltam registros ou movimentos. Consulte o portal do TJBA. |

A verificação de completude se limita à resposta recebida. Exige `timed_out` falso, sucesso de todas as partições de busca e total exato igual ao tamanho da lista retornada. Se faltar essa confirmação ou houver outra página, o comando interrompe a consulta. Não há paginação automática. Mesmo uma resposta completa pode estar desatualizada. Confira a fonte oficial antes de tomar decisões.

### Condições de uso

A [Portaria CNJ nº 374, de 14/08/2026](https://atos.cnj.jus.br/atos/detalhar/6972) alterou os arts. 3º e 4º da Portaria Presidência nº 160/2020. Consulte também o [Termo de Uso](https://datajud-wiki.cnj.jus.br/api-publica/termo-uso/) antes de usar a interface.

- Use os dados apenas para fins lícitos, autorizados e não comerciais. É proibido alterar, distribuir, vender ou explorar comercialmente os dados. A licença MIT do código não se estende aos dados.
- Cite o CNJ e o DataJud em aplicações, painéis, estudos e publicações derivados. Observe a orientação do termo sobre comunicar ao CNJ materiais disponibilizados ao público.
- O usuário responde pelo uso. O CNJ não assegura exatidão, integridade ou atualização das remessas dos tribunais. Os dados de processos em segredo de justiça são excluídos ou anonimizados.

As integrações foram testadas com respostas simuladas. Não há cálculo de prazo, protocolo ou consulta ao inteiro teor.

## English guide

LexOpen checks the format and check digits of Brazilian court numbers. Run the examples above from the extracted directory using Python 3.10+ and its standard library. The first three commands work offline. **indexar** groups matching lines by case number. **mascarar** masks email addresses before numeric identifiers and offers partial pattern masking only. Treat all results as sensitive. **tjba** sends a case number to the public CNJ endpoint using DATAJUD_KEY. **sugerir-testes** uses OPENAI_API_KEY and OPENAI_MODEL to request test ideas from a fixed prompt and may incur charges. Both integrations use mocks in the test suite.

For authorized, lawful, non-commercial use only. Credit CNJ and DataJud. Do not modify, redistribute, sell or commercially exploit the data. The MIT license covers code only. Empty results are inconclusive. Check the TJBA portal. An incomplete search exits with code 1 without printing partial results.

## Como contribuir / Contributing

Abra uma issue com entrada fictícia, resultado esperado e versão do Python. Para correções, inclua um teste de regressão. Nunca envie documentos judiciais, dados pessoais ou credenciais.

Please submit synthetic examples only, include a regression test for fixes and run the test command above before opening a pull request. Contributions are welcome under the [MIT license](LICENSE).
