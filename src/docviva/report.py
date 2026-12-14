"""Relatório em texto e gráfico SVG determinístico do DocViva."""

from __future__ import annotations

import html

from .core import KIND_LABELS, KIND_ORDER, ScanResult


def format_report(result: ScanResult, title: str) -> str:
    s = result.stats
    lines = [
        title,
        f"Pasta: {result.root}",
        f"Arquivos Markdown lidos: {s['arquivos_md']} "
        f"({', '.join(result.files) if result.files else 'nenhum'})",
        f"Títulos (âncoras possíveis): {s['titulos']}",
        f"Links locais certos: {s['links_locais_ok']} · quebrados: {s['links_quebrados']}",
        f"Âncoras certas: {s['ancoras_ok']} · quebradas: {s['ancoras_quebradas']}",
        f"Caminhos citados certos: {s['caminhos_ok']} · "
        f"inexistentes: {s['caminhos_inexistentes']}",
        f"Comandos com alvo: {s['comandos_ok']} · sem alvo: {s['comandos_sem_alvo']}",
        f"Links externos (só listados, sem rede): {s['externos_listados']}",
        "",
    ]
    if result.findings:
        lines.append(f"Marcas do revisor — {len(result.findings)} achado(s) de drift:")
        for i, f in enumerate(result.findings, start=1):
            lines.append(f" {i:>2}. [{KIND_LABELS[f.kind]}] {f.file}:{f.line} → {f.target}")
            detail = f"     {f.detail}."
            if f.suggestion:
                detail += f" Talvez seja: {f.suggestion}"
            lines.append(detail)
    else:
        lines.append("Nenhuma marca: a documentação confere com o disco.")
    if result.external:
        lines.append("")
        lines.append("Links externos (não buscados — sem rede):")
        for e in result.external:
            lines.append(f"  - {e.file}:{e.line} {e.url}")
    return "\n".join(lines) + "\n"


def grafico_svg(result: ScanResult) -> str:
    """Gráfico dos achados como prova marcada: régua, barra de cor e margem.

    Gerado só dos números reais da varredura; determinístico byte a byte.
    """
    counts = [(kind, result.stats.get(f"achados_{kind}", 0)) for kind in KIND_ORDER]
    total = sum(n for _, n in counts)
    max_n = max([n for _, n in counts] + [1])
    width, height = 820, 460
    left, top, bar_h, gap = 262, 176, 40, 24
    max_w = width - left - 118
    mao = "'Segoe Script','Bradley Hand','Comic Sans MS',cursive"
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img">',
        "<title>DocViva — drift encontrado no exemplo embutido</title>",
        # mesa de madeira e folha de prova
        f'<rect width="{width}" height="{height}" fill="#4a3826"/>',
        f'<rect x="46" y="22" width="{width - 84}" height="{height - 44}" fill="#f4efe1" '
        'stroke="#c9bda0"/>',
    ]
    # marcas de corte nos cantos da folha
    for cx, cy in [(58, 34), (width - 50, 34), (58, height - 34),
                   (width - 50, height - 34)]:
        parts.append(
            f'<path d="M{cx - 9} {cy} H{cx + 9} M{cx} {cy - 9} V{cy + 9}" '
            'stroke="#26221c" stroke-width="1" opacity="0.5"/>'
        )
    # barra de cor da prova
    cores = ["#26221c", "#3d6b7a", "#a51f16", "#d9a441",
             "#8a7a5c", "#5d5342", "#c9bda0", "#efe8d6"]
    seg = (width - 220) // len(cores)
    for i, cor in enumerate(cores):
        parts.append(
            f'<rect x="{110 + i * seg}" y="40" width="{seg}" height="9" fill="{cor}"/>'
        )
    # régua metálica vertical encostada à esquerda
    parts.append('<rect x="52" y="70" width="26" height="330" fill="#b9bcc0" '
                 'stroke="#6d7075"/>')
    for i in range(34):
        y = 78 + i * 10
        tick = 14 if i % 5 == 0 else 8
        parts.append(
            f'<line x1="{78 - tick}" y1="{y}" x2="78" y2="{y}" '
            'stroke="#33363a" stroke-width="1"/>'
        )
    parts += [
        '<text x="104" y="86" font-family="Courier New, monospace" font-size="12" '
        'letter-spacing="2" fill="#5d5342">PROVA Nº 405 · DOCUMENTAÇÃO × DISCO</text>',
        '<text x="104" y="128" font-family="Georgia, serif" font-size="34" '
        'fill="#26221c">Doc<tspan fill="#a51f16" font-style="italic">Viva</tspan>'
        '<tspan font-size="20" fill="#5d5342"> — marcas na margem</tspan></text>',
        f'<text x="104" y="152" font-family="Georgia, serif" font-style="italic" '
        f'font-size="15" fill="#5d5342">Exemplo embutido: {total} achado(s) de drift em '
        f'{result.stats.get("arquivos_md", 0)} arquivo(s) Markdown</text>',
        f'<line x1="104" y1="162" x2="{width - 70}" y2="162" stroke="#26221c" '
        'stroke-width="3"/>',
    ]
    y = top
    for kind, n in counts:
        label = html.escape(KIND_LABELS[kind])
        bar_w = int(max_w * n / max_n) if n else 0
        parts.append(
            f'<text x="{left - 16}" y="{y + bar_h // 2 + 5}" text-anchor="end" '
            f'font-family="Georgia, serif" font-size="15" fill="#26221c">{label}</text>'
        )
        # trilho pontilhado, como linha de sumário
        parts.append(
            f'<line x1="{left}" y1="{y + bar_h - 4}" x2="{left + max_w}" '
            f'y2="{y + bar_h - 4}" stroke="#b3a37f" stroke-width="2" '
            'stroke-dasharray="1 6" stroke-linecap="round"/>'
        )
        if bar_w:
            parts.append(
                f'<rect x="{left}" y="{y}" width="{bar_w}" height="{bar_h - 10}" '
                'fill="#a51f16" opacity="0.88"/>'
            )
            # sublinhado ondulado de revisor sob a barra
            wave = []
            x = left
            up = True
            while x < left + bar_w:
                wave.append(f"{x},{y + bar_h + 3 if up else y + bar_h + 7}")
                x += 10
                up = not up
            parts.append(
                f'<polyline points="{" ".join(wave)}" fill="none" '
                'stroke="#a51f16" stroke-width="1.8"/>'
            )
        # correção manuscrita na margem direita: traço ligando + número circulado
        parts.append(
            f'<line x1="{left + max_w + 8}" y1="{y + bar_h // 2 - 4}" '
            f'x2="{left + max_w + 40}" y2="{y + bar_h // 2 - 8}" '
            'stroke="#a51f16" stroke-width="2.2"/>'
        )
        parts.append(
            f'<ellipse cx="{left + max_w + 66}" cy="{y + bar_h // 2 - 4}" rx="21" '
            'ry="19" fill="none" stroke="#a51f16" stroke-width="2.6" '
            f'transform="rotate(-6 {left + max_w + 66} {y + bar_h // 2 - 4})"/>'
        )
        parts.append(
            f'<text x="{left + max_w + 66}" y="{y + bar_h // 2 + 4}" '
            f'text-anchor="middle" font-family="{mao}" font-size="21" '
            f'fill="#a51f16">{n}</text>'
        )
        y += bar_h + gap
    parts.append(
        f'<text x="{width - 86}" y="{height - 58}" text-anchor="end" '
        f'font-family="{mao}" font-size="19" fill="#a51f16" '
        f'transform="rotate(-2 {width - 86} {height - 58})">'
        'conferir tudo isto!</text>'
    )
    parts.append(
        f'<text x="104" y="{height - 40}" font-family="Georgia, serif" '
        'font-size="13" fill="#5d5342">Gerado por `bin/ara405 grafico` a partir da '
        "varredura real do exemplo — sem rede.</text>"
    )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"
