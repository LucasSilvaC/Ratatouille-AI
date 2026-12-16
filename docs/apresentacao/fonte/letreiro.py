"""Desenha o letreiro do último slide como curvas, para não depender da fonte instalada.

Uso, na raiz do repositório (precisa de fonttools e da Brush Script MT, que vem com o Office):
    python apresentacao/fonte/letreiro.py
"""
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

TEXTO = "Por hoje é só, pessoal!"
fonte = TTFont("C:/Windows/Fonts/BRUSHSCI.TTF")
glifos, mapa = fonte.getGlyphSet(), fonte.getBestCmap()
curvas = SVGPathPen(glifos, ntos=lambda n: str(round(n)))
limites = BoundsPen(glifos)
x = 0
for letra in TEXTO:
    glifo = glifos[mapa[ord(letra)]]
    for pena in (curvas, limites):
        glifo.draw(TransformPen(pena, (1, 0, 0, -1, x, 0)))
    x += glifo.width
x0, y0, x1, y1 = limites.bounds
m = 110  # folga para o contorno e a sombra
caixa = f"{x0 - m:.0f} {y0 - m:.0f} {x1 - x0 + 2 * m:.0f} {y1 - y0 + 2 * m:.0f}"
destino = Path(__file__).parent.parent / "assets" / "letreiro.svg"
destino.write_text(
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{caixa}">'
    f'<path d="{curvas.getCommands()}" fill="#fff6e2" stroke="#fff6e2" stroke-width="14" '
    'stroke-linejoin="round"/></svg>\n',
    encoding="utf-8",
)
print(caixa)
