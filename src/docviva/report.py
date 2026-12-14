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
    """Gráfico de barras dos achados por tipo, gerado só dos números reais."""
    counts = [(kind, result.stats.get(f"achados_{kind}", 0)) for kind in KIND_ORDER]
    total = sum(n for _, n in counts)
    max_n = max([n for _, n in counts] + [1])
    width, height = 820, 460
    left, top, bar_h, gap = 250, 118, 52, 26
    max_w = width - left - 90
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img">',
        "<title>DocViva — drift encontrado no exemplo embutido</title>",
        f'<rect width="{width}" height="{height}" fill="#f7f1e3"/>',
        f'<rect x="34" y="26" width="{width - 68}" height="{height - 52}" fill="#fffdf6" '
        'stroke="#d8cdb4"/>',
        '<line x1="86" y1="26" x2="86" y2="434" stroke="#c0392b" stroke-width="1.5" opacity="0.55"/>',
        '<text x="110" y="66" font-family="Georgia, serif" font-size="27" '
        'fill="#2b2620">DocViva — marcas do revisor</text>',
        f'<text x="110" y="92" font-family="Georgia, serif" font-size="15" '
        f'fill="#6b5f4c">Exemplo embutido: {total} achado(s) de drift em '
        f'{result.stats.get("arquivos_md", 0)} arquivo(s) Markdown</text>',
    ]
    y = top
    for kind, n in counts:
        label = html.escape(KIND_LABELS[kind])
        bar_w = int(max_w * n / max_n) if n else 0
        parts.append(
            f'<text x="{left - 14}" y="{y + bar_h // 2 + 5}" text-anchor="end" '
            f'font-family="Georgia, serif" font-size="15" fill="#2b2620">{label}</text>'
        )
        parts.append(
            f'<rect x="{left}" y="{y}" width="{max_w}" height="{bar_h}" fill="#efe7d2"/>'
        )
        if bar_w:
            parts.append(
                f'<rect x="{left}" y="{y}" width="{bar_w}" height="{bar_h}" fill="#b3271e"/>'
            )
            # sublinhado ondulado de revisor sob a barra
            wave = []
            x = left
            up = True
            while x < left + bar_w:
                wave.append(f"{x},{y + bar_h + 7 if up else y + bar_h + 11}")
                x += 10
                up = not up
            parts.append(
                f'<polyline points="{" ".join(wave)}" fill="none" '
                'stroke="#b3271e" stroke-width="1.6"/>'
            )
        parts.append(
            f'<circle cx="{left + max_w + 34}" cy="{y + bar_h // 2}" r="17" fill="none" '
            'stroke="#b3271e" stroke-width="2"/>'
        )
        parts.append(
            f'<text x="{left + max_w + 34}" y="{y + bar_h // 2 + 6}" text-anchor="middle" '
            f'font-family="Georgia, serif" font-size="17" fill="#b3271e">{n}</text>'
        )
        y += bar_h + gap
    parts.append(
        f'<text x="110" y="{height - 44}" font-family="Georgia, serif" font-size="13" '
        'fill="#6b5f4c">Gerado por `bin/ara405 grafico` a partir da varredura real do '
        "exemplo — sem rede.</text>"
    )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"
