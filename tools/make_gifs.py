#!/usr/bin/env python3
"""Gera assets/demo.gif (820x460, ~15 s) e assets/print.png com PIL.

Tema: revisão de provas tipográficas — papel, margem vermelha e marcas
de revisor que aparecem uma a uma sobre os achados reais do exemplo.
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
PAPER = (255, 253, 246)
DESK = (233, 224, 203)
INK = (43, 38, 32)
MUTED = (107, 95, 76)
RED = (179, 39, 30)
RULE = (216, 205, 180)

SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SERIF_I = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"


def font(path: str, size: int):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def wavy(draw: ImageDraw.ImageDraw, x0: int, x1: int, y: int, frac: float) -> None:
    end = x0 + int((x1 - x0) * max(0.0, min(1.0, frac)))
    points = [(x, y + int(3 * math.sin((x - x0) / 6.0))) for x in range(x0, end, 4)]
    if len(points) > 1:
        draw.line(points, fill=RED, width=3)


def frame(progress: float, findings, stats) -> Image.Image:
    img = Image.new("RGB", (W, H), DESK)
    d = ImageDraw.Draw(img)
    d.rectangle([28, 20, W - 28, H - 20], fill=PAPER, outline=RULE, width=2)
    d.line([104, 20, 104, H - 20], fill=(192, 57, 43), width=2)
    for y in range(96, H - 30, 34):
        d.line([28, y, W - 28, y], fill=(240, 233, 214), width=1)

    d.text((128, 42), "ARA 405 · FERRAMENTA LOCAL E PRIVADA",
           font=font(SERIF, 13), fill=MUTED)
    d.text((128, 62), "Doc", font=font(SERIF_B, 44), fill=INK)
    d.text((212, 62), "Viva", font=font(SERIF_I, 44), fill=RED)
    d.text((128, 114), "A documentação, conferida com o disco.",
           font=font(SERIF_I, 18), fill=MUTED)

    shown = findings[:5]
    y = 150
    for i, f in enumerate(shown):
        local = progress * (len(shown) + 1) - i  # 0..1 dentro deste item
        if local <= 0:
            break
        label = f"{KIND_LABELS[f.kind]} · {f.file}:{f.line}"
        d.text((128, y), label, font=font(SERIF, 16), fill=MUTED)
        target = f.target if len(f.target) <= 44 else f.target[:43] + "…"
        d.text((128, y + 22), target, font=font(MONO, 19), fill=INK)
        width = int(d.textlength(target, font=font(MONO, 19)))
        wavy(d, 128, 128 + width, y + 48, local)
        if local > 0.55:  # número circulado à margem, como revisor
            d.ellipse([52, y + 8, 88, y + 44], outline=RED, width=3)
            num = str(i + 1)
            tw = d.textlength(num, font=font(SERIF_B, 20))
            d.text((70 - tw / 2, y + 15), num, font=font(SERIF_B, 20), fill=RED)
        y += 52

    if progress > 0.82:  # carimbo final
        stamp = Image.new("RGBA", (230, 64), (0, 0, 0, 0))
        sd = ImageDraw.Draw(stamp)
        sd.rounded_rectangle([4, 4, 226, 60], radius=8, outline=RED + (220,), width=4)
        sd.rounded_rectangle([11, 11, 219, 53], radius=6, outline=RED + (220,), width=2)
        text = f"{stats['total_achados']} MARCAS"
        tw = sd.textlength(text, font=font(SERIF_B, 26))
        sd.text(((230 - tw) / 2, 17), text, font=font(SERIF_B, 26), fill=RED + (230,))
        stamp = stamp.rotate(7, expand=True, resample=Image.BICUBIC)
        img.paste(stamp, (W - 300, 44), stamp)

    footer = (f"{stats['arquivos_md']} arquivos .md · {stats['links_locais_ok']} links certos · "
              f"{stats['comandos_ok']} comandos com alvo · externos só listados")
    d.text((128, H - 48), footer, font=font(SERIF_I, 15), fill=MUTED)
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
