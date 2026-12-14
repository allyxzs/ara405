# Projeto Exemplo

Um projeto fictício cuja documentação envelheceu — é nele que o
DocViva faz a demonstração. Comece pelo [guia](docs/guia.md) e
depois siga a [instalação](docs/instalacao.md).

![diagrama da arquitetura](assets/diagrama.png)

## Uso

Rode o programa principal, que vive em `src/app.py`:

```bash
python -m app
make test
npm run dev
```

Para publicar uma versão nova, use `make publicar` e gere o
pacote com `npm run build`.

## Configuração

Copie o arquivo de exemplo `config/exemplo.toml` para a sua
pasta de configuração e ajuste os valores. O roteiro de subida
fica em `scripts/deploy.sh`.

Veja também a seção de [uso](#uso), os detalhes de
[configuração avançada](#configuracao-avancada) e a
[documentação externa](https://example.org/documentacao).
