<p align="center"><img src="assets/logo.svg" width="150" alt="Logo do DocViva: prova em papel jornal sobre a mesa, régua metálica, sinal de deleatur na margem e lápis vermelho"></p>

# ARA 405 · DocViva

<p align="center"><em>A documentação, conferida com o disco.</em></p>

![DocViva revisando o exemplo embutido: sobre a mesa de revisão, cada trecho impresso ganha um traço vermelho ligando-o à correção manuscrita na margem](assets/demo.gif)

O DocViva é um revisor de provas para a documentação do seu projeto.
Ele lê o `README.md` e os demais arquivos Markdown de uma pasta e
marca, em vermelho, tudo o que a documentação promete e o disco não
cumpre mais: link local que aponta para arquivo renomeado, âncora de
título que mudou, caminho citado em código que sumiu, comando de
build que não existe mais. Roda **só na sua máquina**, em Python 3.12
com biblioteca padrão apenas — sem instalar nada, sem mandar código
para a nuvem e **sem rede**: links externos são apenas listados,
nunca buscados.

![Mesa de revisão do DocViva: prova em papel jornal com régua metálica, barra de cor, as quatro primeiras marcas ligadas às correções da margem e o lápis vermelho](assets/print.png)

## O que é conferido

- **Links locais quebrados** — links e imagens em Markdown cujo
  destino não existe, incluindo definições de referência.
- **Âncoras internas quebradas** — atalhos do tipo `#uso` ou
  `docs/guia.md#instalacao` sem título correspondente, seguindo a
  regra de âncoras do GitHub (minúsculas, sem pontuação, títulos
  repetidos ganham sufixo `-1`, `-2`…).
- **Caminhos citados inexistentes** — caminhos mencionados em
  trechos de código e blocos cercados, como scripts e arquivos de
  exemplo citados no texto que não estão no disco.
- **Comandos sem alvo** — alvos de `make` sem entrada no Makefile,
  scripts de npm/yarn/pnpm/bun sem entrada no package.json e
  módulos citados para execução que não existem na pasta nem em
  `src/`.

Cada marca traz arquivo, linha, alvo e, quando há um candidato
parecido no disco, uma sugestão do revisor (“talvez seja…”).

A interface web é a mesa desse revisor: uma prova de impressão em
papel jornal — com marcas de corte, barra de cor e régua metálica
encostada — sobre a madeira, o lápis vermelho descansando na folha.
Os achados aparecem como trechos impressos riscados, ligados por um
traço às correções manuscritas na margem direita, cada uma com seu
sinal clássico de revisão: o laço do *deleatur* para link que sumiu,
o acento circunflexo de inserção para âncora órfã, as setas de
transposição para caminho trocado e o círculo de dúvida para comando
sem alvo. Os números certos viram a “ficha da prova” com pontilhado
de sumário, o total de marcas é circulado à mão e os links externos
descem para as notas de rodapé.

## Valores reais do exemplo embutido

A pasta [exemplo](exemplo/README.md) traz um projeto fictício cuja
documentação envelheceu de propósito. A revisão dela, hoje, é:

| Medida | Valor |
| --- | ---: |
| Arquivos Markdown lidos | 2 |
| Títulos (âncoras possíveis) | 4 |
| **Achados de drift** | **9** |
| Links locais quebrados | 2 |
| Âncoras quebradas | 2 |
| Caminhos citados inexistentes | 3 |
| Comandos sem alvo | 2 |
| Links locais certos | 2 |
| Âncoras certas | 2 |
| Caminhos citados certos | 2 |
| Comandos com alvo | 4 |
| Links externos só listados | 2 |

![Gráfico de barras dos achados do exemplo por tipo, gerado pelo próprio DocViva](assets/grafico.svg)

## Como rodar

Requer apenas Python 3.12 ou mais novo. Nada para instalar.

```bash
./bin/ara405 demo            # revisa o exemplo embutido
./bin/ara405 scan ~/projeto  # revisa a sua pasta (sai 1 se houver drift)
./bin/ara405 scan ~/projeto --json
./bin/ara405 serve           # interface web em http://127.0.0.1:4050
./bin/ara405 grafico         # regenera assets/grafico.svg
./bin/ara405 help
```

Também há atalhos no Makefile: `make demo`, `make test`,
`make serve`, `make grafico`, `make assets` e `make check`.

O código de saída do `scan` foi pensado para CI local: `0` quando a
documentação confere, `1` quando há marcas, `2` para erro de uso.

## Privacidade

- O servidor escuta **somente em 127.0.0.1:4050**; nada fica exposto
  na rede local nem na internet.
- Nenhuma requisição externa é feita: links `http`/`https` da
  documentação são listados no relatório, nunca abertos.
- A varredura lê apenas os arquivos Markdown da pasta indicada e
  confere a existência dos alvos citados; o conteúdo do seu projeto
  não sai da máquina e nada é gravado em disco pela revisão.

## API JSON

| Rota | Método | Resposta |
| --- | --- | --- |
| `/` | GET | interface web (mesa de revisão tipográfica) |
| `/api/health` | GET | `{"ok": true, "service": "ara405-docviva", "version": "0.1.0"}` |
| `/api/demo` | GET | revisão do exemplo embutido em JSON |
| `/api/scan` | POST | corpo `{"path": "pasta"}` → revisão da pasta |
| `/api/grafico.svg` | GET | gráfico SVG dos achados do exemplo |

Erros seguem o mesmo formato JSON (`{"error": "…"}`): `400` para
corpo inválido ou caminho que não é pasta, `404` para rota ou pasta
inexistente e `405` para método não permitido na rota.

## Testes

```bash
make test
```

A suíte usa `unittest` da biblioteca padrão e cobre âncoras no
estilo do GitHub, extração de caminhos e comandos, pastas limpas e
com drift, os valores exatos do exemplo embutido, o gráfico
conferido byte a byte contra [assets/grafico.svg](assets/grafico.svg)
e a API inteira (200/400/404/405) num servidor efêmero local.

## Estrutura

```text
bin/ara405
src/docviva/core.py
src/docviva/report.py
src/docviva/web.py
src/docviva/server.py
src/docviva/cli.py
tests/test_docviva.py
tools/make_gifs.py
exemplo/README.md
assets/logo.svg
assets/demo.gif
assets/print.png
assets/grafico.svg
```

- `src/docviva/core.py` — a varredura: âncoras, links, caminhos e comandos.
- `src/docviva/report.py` — relatório em texto e gráfico SVG determinístico.
- `src/docviva/web.py` — a mesa de revisão: prova em papel jornal, régua, margem manuscrita e lápis vermelho (HTML/CSS/SVG/JS embutidos, offline).
- `src/docviva/server.py` — servidor local e API JSON.
- `src/docviva/cli.py` — comandos `demo`, `scan`, `serve`, `grafico`, `help`.
- `tools/make_gifs.py` — gera `assets/demo.gif` e `assets/print.png` (820×460).

## Limitações

- Links externos nunca são verificados (é de propósito: sem rede);
  eles aparecem listados para conferência manual.
- Caminhos absolutos do sistema e trechos com curingas, variáveis ou
  marcadores de posição são ignorados para evitar falso positivo.
- Comandos são reconhecidos em trechos e blocos de código; comandos
  citados em prosa corrida não são conferidos.
- A conferência de comandos olha o Makefile e o package.json da
  pasta do documento e da raiz varrida; monorepos com alvos em
  subpastas distantes podem gerar marcas para revisar à mão.
- Só arquivos Markdown (`.md` e `.markdown`) são lidos como
  documentação; pastas como `.git` e `node_modules` são puladas.

## Licença

MIT — veja [LICENSE](LICENSE). Copyright (c) 2026 allyxzs.
Histórico de versões em [CHANGELOG.md](CHANGELOG.md).
