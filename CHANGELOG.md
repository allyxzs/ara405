# Changelog

## Redesenho da interface — 2026-12-14

- Nova identidade da interface web: mesa de revisão tipográfica. A prova
  em papel jornal (marcas de corte, barra de cor, cabeçalho de jornal)
  fica sobre a madeira, com régua metálica à esquerda e lápis vermelho
  sobre a folha; os achados são trechos impressos riscados, ligados por
  um traço às correções manuscritas na margem direita, com os sinais
  clássicos de revisor (deleatur, inserção, transposição, dúvida e
  “stet” quando está limpo). Estatísticas como ficha da prova com
  pontilhado, total circulado à mão e externos em notas de rodapé —
  sem cartões nem tabela.
- `assets/demo.gif`, `assets/print.png`, `assets/logo.svg` e
  `assets/grafico.svg` regenerados na nova identidade, com os mesmos
  valores reais do exemplo embutido. Núcleo, CLI, API JSON e testes
  inalterados.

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
