#!/usr/bin/env python3
"""Gera o contributions.svg: barra do ano em relação ao anterior e contribuições do último ano.

Precisa do gh instalado e logado. Uso: python3 gerar_contribuicoes.py [destino.svg]
"""
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

USUARIO = "1-12hr-2"
CONSULTA = """query($login: String!) { user(login: $login) { contributionsCollection {
  contributionCalendar { totalContributions weeks { contributionDays {
    date weekday contributionCount contributionLevel } } } } } }"""
CONSULTA_ANO = """query($login: String!, $de: DateTime!, $ate: DateTime!) { user(login: $login) {
  contributionsCollection(from: $de, to: $ate) { contributionCalendar { totalContributions } } } }"""
CORES = {
    "NONE": "#1b212b",
    "FIRST_QUARTILE": "#1757ac",
    "SECOND_QUARTILE": "#257de0",
    "THIRD_QUARTILE": "#519ced",
    "FOURTH_QUARTILE": "#9dc8f7",
}
MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()
CELULA, PASSO, X0, Y0, LARGURA, ALTURA = 12, 15, 46, 136, 860, 282
MARGEM, BARRA_Y, BARRA_H, TITULO_Y = 20, 42, 14, 94


def consultar(consulta, **variaveis):
    comando = ["gh", "api", "graphql", "-f", f"query={consulta}", "-f", f"login={USUARIO}"]
    for nome, valor in variaveis.items():
        comando += ["-f", f"{nome}={valor}"]
    saida = subprocess.run(comando, check=True, capture_output=True, text=True).stdout
    return json.loads(saida)["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def total_do_ano(ano):
    return consultar(CONSULTA_ANO, de=f"{ano}-01-01T00:00:00Z", ate=f"{ano}-12-31T23:59:59Z")["totalContributions"]


def barra(atual, anterior):
    # Ao bater a meta, a barra e os números travam em 100%.
    atual = min(atual, anterior)
    parte = atual / anterior if anterior else 1
    pct = "100%" if parte == 1 else f"{int(parte * 1000) / 10:.1f}".replace(".", ",") + "%"
    total = LARGURA - 2 * MARGEM
    cheio = max(BARRA_H, parte * total) if atual else 0
    medidas = f'x="{MARGEM}" y="{BARRA_Y}" height="{BARRA_H}"'
    return [
        '<defs><linearGradient id="g"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
        '<stop offset=".5" stop-color="#fff" stop-opacity=".12"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>'
        f'</linearGradient><clipPath id="r"><rect {medidas} width="{total}" rx="7"/></clipPath></defs>',
        f'<text class="n" x="{MARGEM}" y="{BARRA_Y - 10}">{atual}/{anterior}</text>',
        f'<text class="n" x="{LARGURA - MARGEM}" y="{BARRA_Y - 10}" text-anchor="end">{pct}</text>',
        f'<g clip-path="url(#r)"><rect {medidas} width="{total}" fill="#1b212b"/>',
        f'<rect class="b" {medidas} width="{cheio:.1f}" rx="7" fill="#519ced"/>',
        f'<rect class="l" {medidas} width="120" fill="url(#g)"/></g>',
    ]


def desenhar(calendario, atual, anterior):
    semanas = calendario["weeks"]
    total = f"{calendario['totalContributions']:,}".replace(",", ".")
    ultimo = date.fromisoformat(semanas[-1]["contributionDays"][-1]["date"])
    titulo = f"{total} contribuições no último ano"
    p = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {LARGURA} {ALTURA}" '
        f'width="{LARGURA}" height="{ALTURA}" role="img" aria-label="{titulo}">',
        "<style>text{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif;"
        "fill:#9198a1;font-size:12px}.t{fill:#f0f6fc;font-size:18px;font-weight:600}"
        ".s{animation:a .4s ease-out backwards}@keyframes a{from{opacity:0}}"
        ".n{fill:#f0f6fc;font-size:14px;font-weight:600}.b{animation:c 1.4s ease-out}@keyframes c{from{width:0}}"
        ".l{animation:l 2.4s linear infinite}"
        f"@keyframes l{{from{{transform:translateX(-120px)}}to{{transform:translateX({LARGURA - 2 * MARGEM}px)}}}}"
        "@media(prefers-reduced-motion:reduce){.s,.b{animation:none}.l{display:none}}</style>",
        f'<rect x=".5" y=".5" width="{LARGURA - 1}" height="{ALTURA - 1}" rx="10" fill="#0d1117" stroke="#3d444d"/>',
        f'<text class="t" x="20" y="{TITULO_Y}">{titulo}</text>',
        f'<text x="{LARGURA - 20}" y="{TITULO_Y}" text-anchor="end">até {ultimo:%d/%m/%Y}</text>',
    ]
    p += barra(atual, anterior)
    for dia, nome in ((1, "seg"), (3, "qua"), (5, "sex")):
        p.append(f'<text x="{X0 - 8}" y="{Y0 + dia * PASSO + 10}" text-anchor="end">{nome}</text>')

    # O nome do mês fica na primeira semana que começa nele.
    inicios, anterior = [], None
    for i, semana in enumerate(semanas):
        mes = int(semana["contributionDays"][0]["date"][5:7])
        if mes != anterior:
            inicios.append((i, mes))
            anterior = mes
    for n, (i, mes) in enumerate(inicios):
        fim = inicios[n + 1][0] if n + 1 < len(inicios) else len(semanas)
        if fim - i >= 2:
            p.append(f'<text x="{X0 + i * PASSO}" y="{Y0 - 9}">{MESES[mes - 1]}</text>')

    for i, semana in enumerate(semanas):
        p.append(f'<g class="s" style="animation-delay:{i * 0.015:.3f}s">')
        for d in semana["contributionDays"]:
            p.append(
                f'<rect x="{X0 + i * PASSO}" y="{Y0 + d["weekday"] * PASSO}" width="{CELULA}" height="{CELULA}" '
                f'rx="2.5" fill="{CORES[d["contributionLevel"]]}"/>'
            )
        p.append("</g>")

    fim_x, y = X0 + len(semanas) * PASSO - (PASSO - CELULA), Y0 + 7 * PASSO + 14
    inicio = fim_x - 30 - len(CORES) * PASSO
    p.append(f'<text x="{inicio - 6}" y="{y + 10}" text-anchor="end">menos</text>')
    for n, cor in enumerate(CORES.values()):
        p.append(f'<rect x="{inicio + n * PASSO}" y="{y}" width="{CELULA}" height="{CELULA}" rx="2.5" fill="{cor}"/>')
    p.append(f'<text x="{fim_x}" y="{y + 10}" text-anchor="end">mais</text>')
    return "\n".join(p + ["</svg>", ""])


if __name__ == "__main__":
    destino = Path(sys.argv[1] if len(sys.argv) > 1 else "contributions.svg")
    ano = date.today().year
    destino.write_text(desenhar(consultar(CONSULTA), total_do_ano(ano), total_do_ano(ano - 1)), encoding="utf-8")
    print(f"Gerado: {destino}")
