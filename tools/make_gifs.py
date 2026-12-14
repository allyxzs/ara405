#!/usr/bin/env python3
"""Gera assets/demo.gif (820x460, ~15 s) e assets/print.png com PIL.

Tema: mesa de revisão tipográfica — prova em papel jornal sobre madeira,
régua metálica à esquerda, barra de cor, trechos impressos e correções
manuscritas em vermelho na margem direita, ligadas por um traço de lápis.
Os achados são os reais do exemplo embutido.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from docviva.core import KIND_LABELS, scan  # noqa: E402

W, H = 820, 460
PAPER = (244, 239, 225)
INK = (38, 34, 28)
MUTED = (93, 83, 66)
RED = (165, 31, 22)
RULE = (201, 189, 160)
SILVER = (185, 188, 192)

SERIF = "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf"
SERIF_B = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
SERIF_I = "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

NOTAS = {
    "link": "deleatur —\ndestino sumiu!",
    "ancora": "inserir título?\nâncora órfã",
    "caminho": "este caminho\nnão confere",
    "comando": "sem alvo —\nconferir a receita",
}


def font(path: str, size: int):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def clamp(v: float) -> float:
    return max(0.0, min(1.0, v))


def wavy(draw, x0, x1, y, frac):
    end = x0 + int((x1 - x0) * clamp(frac))
    points = [(x, y + int(3 * math.sin((x - x0) / 6.0))) for x in range(x0, end, 4)]
    if len(points) > 1:
        draw.line(points, fill=RED, width=3)


def simbolo(draw, kind, x, y):
    """Sinal de revisor desenhado à mão: deleatur, inserção, troca, dúvida."""
    if kind == "link":  # deleatur: laço
        pts = [(x + 26 + int(13 * math.cos(t)), y + 14 + int(11 * math.sin(t)))
               for t in [i / 9 for i in range(28)]]
        draw.line(pts + [(x + 38, y + 24)], fill=RED, width=3)
    elif kind == "ancora":  # caret de inserção
        draw.line([(x + 4, y + 26), (x + 17, y + 4), (x + 30, y + 26)],
                  fill=RED, width=3)
        draw.line([(x + 17, y + 4), (x + 17, y + 29)], fill=RED, width=3)
    elif kind == "caminho":  # transposição
        draw.arc([x + 2, y + 2, x + 34, y + 20], 180, 350, fill=RED, width=3)
        draw.arc([x + 2, y + 12, x + 34, y + 30], 0, 170, fill=RED, width=3)
    else:  # comando: círculo de dúvida
        draw.ellipse([x + 3, y + 2, x + 31, y + 29], outline=RED, width=3)
        draw.text((x + 12, y + 5), "?", font=font(SERIF_B, 19), fill=RED)


def nota_margem(kind, suggestion, alpha):
    """Correção manuscrita (itálico inclinado) numa camada transparente."""
    layer = Image.new("RGBA", (212, 62), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    simbolo(d, kind, 2, 8)
    text = NOTAS.get(kind, "conferir")
    if suggestion:
        text = f"talvez seja\n{suggestion} ?"
    d.multiline_text((46, 4), text, font=font(SERIF_I, 17),
                     fill=RED + (255,), spacing=2)
    layer = layer.rotate(1.6, expand=False, resample=Image.BICUBIC)
    if alpha < 1.0:
        layer.putalpha(layer.getchannel("A").point(lambda a: int(a * alpha)))
    return layer


def lapis():
    layer = Image.new("RGBA", (280, 44), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.polygon([(4, 22), (50, 8), (50, 36)], fill=(232, 200, 152, 255))
    d.polygon([(4, 22), (24, 16), (24, 28)], fill=RED + (255,))
    d.rectangle([50, 8, 214, 36], fill=(179, 39, 30, 255))
    d.rectangle([50, 8, 214, 17], fill=(207, 68, 56, 255))
    d.rectangle([50, 27, 214, 36], fill=(140, 26, 18, 255))
    d.rectangle([214, 8, 242, 36], fill=SILVER + (255,))
    d.rectangle([220, 8, 224, 36], fill=(143, 146, 150, 255))
    d.rectangle([232, 8, 236, 36], fill=(143, 146, 150, 255))
    d.rounded_rectangle([242, 10, 276, 34], radius=5, fill=(217, 154, 148, 255))
    return layer.rotate(24, expand=True, resample=Image.BICUBIC)


def frame(progress, findings, stats):
    img = Image.new("RGB", (W, H), (74, 56, 38))
    d = ImageDraw.Draw(img)
    for y in range(0, H, 118):  # tábuas da mesa
        d.rectangle([0, y, W, y + 58], fill=(80, 61, 42))
        d.line([0, y + 117, W, y + 117], fill=(58, 44, 29), width=3)

    # régua metálica
    d.rectangle([26, 34, 56, H - 34], fill=SILVER, outline=(109, 112, 117), width=2)
    for i, y in enumerate(range(48, H - 44, 10)):
        tick = 15 if i % 5 == 0 else 8
        d.line([56 - tick, y, 56, y], fill=(51, 54, 58), width=1)
        if i % 10 == 0:
            d.text((30, y - 6), str(i // 2), font=font(MONO, 10), fill=(51, 54, 58))

    # folha de prova
    d.rectangle([70, 20, W - 18, H - 18], fill=(0, 0, 0))
    d.rectangle([66, 16, W - 22, H - 22], fill=PAPER, outline=RULE, width=2)
    for cx, cy in [(80, 30), (W - 36, 30), (80, H - 36), (W - 36, H - 36)]:
        d.line([cx - 9, cy, cx + 9, cy], fill=MUTED, width=1)
        d.line([cx, cy - 9, cx, cy + 9], fill=MUTED, width=1)
    cores = [INK, (61, 107, 122), RED, (217, 164, 65),
             (138, 122, 92), MUTED, RULE, (239, 232, 214)]
    seg = (W - 260) // len(cores)
    for i, cor in enumerate(cores):
        d.rectangle([130 + i * seg, 30, 130 + (i + 1) * seg, 39], fill=cor)
    d.text((92, 48), "PROVA Nº 405 · DOCUMENTAÇÃO × DISCO · SEM REDE",
           font=font(MONO, 12), fill=MUTED)

    # cabeçalho de jornal
    titulo = [("Doc", INK, SERIF), ("Viva", RED, SERIF_I)]
    tw = sum(d.textlength(t, font=font(f, 48)) for t, _, f in titulo)
    x = (W + 44 - tw) / 2
    for t, cor, f in titulo:
        d.text((x, 64), t, font=font(f, 48), fill=cor)
        x += d.textlength(t, font=font(f, 48))
    slogan = "A documentação, conferida com o disco."
    sw = d.textlength(slogan, font=font(SERIF_I, 17))
    d.text(((W + 44 - sw) / 2, 120), slogan, font=font(SERIF_I, 17), fill=MUTED)
    d.line([92, 148, W - 48, 148], fill=INK, width=4)
    d.line([92, 154, W - 48, 154], fill=INK, width=1)

    if progress > 0.85:  # total circulado à mão
        cx, cy = W - 96, 96
        d.ellipse([cx - 40, cy - 36, cx + 40, cy + 36], outline=RED, width=3)
        num = str(stats["total_achados"])
        nw = d.textlength(num, font=font(SERIF_I, 34))
        d.text((cx - nw / 2, cy - 30), num, font=font(SERIF_I, 34), fill=RED)
        mw = d.textlength("marcas!", font=font(SERIF_I, 17))
        d.text((cx - mw / 2, cy + 8), "marcas!", font=font(SERIF_I, 17), fill=RED)

    shown = findings[:4]
    y = 166
    for i, f in enumerate(shown):
        local = progress * (len(shown) + 1) - i
        if local <= 0:
            break
        d.ellipse([92, y + 4, 122, y + 34], outline=RED, width=3)
        num = str(i + 1)
        nw = d.textlength(num, font=font(SERIF_I, 18))
        d.text((107 - nw / 2, y + 9), num, font=font(SERIF_I, 18), fill=RED)
        d.text((134, y), f"{KIND_LABELS[f.kind]} · {f.file}:{f.line}",
               font=font(SERIF, 15), fill=MUTED)
        target = f.target if len(f.target) <= 38 else f.target[:37] + "…"
        d.text((134, y + 20), target, font=font(MONO, 17), fill=INK)
        width = int(d.textlength(target, font=font(MONO, 17)))
        d.line([134, y + 30, 134 + int(width * clamp(local * 1.6)), y + 30],
               fill=(165, 31, 22), width=2)
        wavy(d, 134, 134 + width, y + 44, local * 1.6)
        for x in range(146 + width, 506, 12):  # pontilhado até a margem
            d.ellipse([x, y + 29, x + 3, y + 32], fill=(179, 163, 127))
        # traço ligando o trecho à correção na margem
        lig = clamp((local - 0.35) / 0.3)
        if lig > 0:
            x0, x1 = 512, 556
            d.line([x0, y + 26, x0 + int((x1 - x0) * lig), y + 21],
                   fill=RED, width=3)
            if lig >= 1:
                d.line([(x1 - 8, y + 14), (x1, y + 21), (x1 - 8, y + 28)],
                       fill=RED, width=3)
        nota_alpha = clamp((local - 0.55) / 0.35)
        if nota_alpha > 0:
            img.paste(nota_margem(f.kind, f.suggestion, nota_alpha),
                      (560, y - 2), nota_margem(f.kind, f.suggestion, nota_alpha))
            d = ImageDraw.Draw(img)
        if i < len(shown) - 1:
            d.line([92, y + 54, W - 48, y + 54], fill=(216, 205, 180), width=1)
        y += 58

    footer = (f"Ficha: {stats['arquivos_md']} arquivos .md · "
              f"{stats['links_locais_ok']} links certos · "
              f"{stats['comandos_ok']} comandos com alvo · externos †")
    d.text((92, H - 48), footer, font=font(SERIF_I, 15), fill=MUTED)
    pencil = lapis()
    img.paste(pencil, (W - 314 + int(progress * 29), H - 108), pencil)
    return img


def main() -> int:
    result = scan(ROOT / "exemplo")
    assets = ROOT / "assets"
    assets.mkdir(exist_ok=True)
    frames = [frame(i / 29, result.findings, result.stats) for i in range(30)]
    frames[0].save(assets / "demo.gif", save_all=True, append_images=frames[1:],
                   duration=500, loop=0, optimize=True)
    frame(1.0, result.findings, result.stats).save(assets / "print.png")
    print(f"demo.gif e print.png gerados ({W}x{H}, 30 quadros de 500 ms)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
