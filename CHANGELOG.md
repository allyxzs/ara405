# Changelog

## 0.1.0 — 2026-12-14

- Primeira versão do ARA 405 DocViva: detector de drift de documentação
  em Python 3.12, só biblioteca padrão, rodando local em 127.0.0.1:4050.
- Varredura do README e dos demais arquivos Markdown: links locais quebrados,
  âncoras internas sem título, caminhos citados em código que não
  existem e comandos de make, npm, yarn, pnpm e python -m sem alvo correspondente.
- Links externos apenas listados — nenhuma busca de rede.
- CLI bin/ara405 (demo, scan, serve, grafico, help),
  interface web em tema de revisão de provas tipográficas e API JSON.
- Exemplo embutido com drift real: 9 achados em 2 arquivos Markdown.
