.PHONY: demo test serve grafico assets check

demo:
	./bin/ara405 demo

test:
	PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v

serve:
	./bin/ara405 serve

grafico:
	./bin/ara405 grafico

assets:
	python3 tools/make_gifs.py

check: test
	./bin/ara405 grafico /tmp/ara405-grafico.svg
	diff assets/grafico.svg /tmp/ara405-grafico.svg
