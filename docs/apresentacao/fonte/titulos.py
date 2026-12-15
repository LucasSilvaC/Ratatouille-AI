"""Desenha os títulos da abertura, do encerramento e dos agradecimentos como curvas e os grava em index.html.

Uso, na raiz do repositório (precisa de fonttools e da Cooper Black, que vem com o Office):
    python apresentacao/fonte/titulos.py
    pnpm exec prettier --write apresentacao/index.html
"""
import re
from pathlib import Path

from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont

fonte = TTFont("C:/Windows/Fonts/COOPBL.TTF")
glifos, mapa = fonte.getGlyphSet(), fonte.getBestCmap()
EM = fonte["head"].unitsPerEm
ALTO = 0.74 * EM
LARGURA = 1720

# Cada linha é uma lista de (trecho, em destaque?). "aperto" é o espaço entre letras, em em;
# "curva" é quanto as letras crescem do meio para as pontas; "passo" separa as linhas.
TITULOS = {
    "título": dict(
        linhas=[[("Ratatouille", False), ("AI", True)]],
        altura=300, curva=0.36, aperto=-0.012, passo=0, caixa=440,
    ),
    "encerramento": dict(
        linhas=[
            [("A IA vai substituir o humano", False)],
            [("ou ", False), ("ampliar seu potencial?", True)],
        ],
        altura=128, curva=0.24, aperto=0.012, passo=172, caixa=390,
    ),
    "agradecimentos": dict(
        linhas=[[("Nosso muito ", False), ("obrigado!", True)]],
        altura=190, curva=0.2, aperto=0.004, passo=0, caixa=270,
    ),
}


class Arco(BasePen):
    """Topo reto e base em arco: as letras das pontas são mais altas que as do meio."""

    def __init__(self, ponto):
        super().__init__(glifos)
        self.ponto, self.d = ponto, []

    def _moveTo(self, a):
        self.d.append("M" + self.ponto(a))

    def _lineTo(self, a):
        self.d.append("L" + self.ponto(a))

    def _curveToOne(self, a, b, c):
        self.d.append("C" + " ".join(map(self.ponto, (a, b, c))))

    def _closePath(self):
        self.d.append("Z")


def desenhar(linhas, altura, curva, aperto, passo, caixa):
    avanco = lambda c: glifos[mapa[ord(c)]].width + aperto * EM
    larguras = [sum(avanco(c) for trecho, _ in linha for c in trecho) for linha in linhas]
    escala = LARGURA / max(larguras)
    n = 0
    letras = []
    for i, linha in enumerate(linhas):
        x = (LARGURA - larguras[i] * escala) / 2
        for trecho, destaque in linha:
            for letra in trecho:

                def ponto(p, x=x, i=i):
                    px = x + p[0] * escala
                    extra = curva * (2 * px / LARGURA - 1) ** 2
                    topo = i * (passo + altura * extra)
                    return f"{px:.0f} {topo + (1 - p[1] / ALTO) * altura * (1 + extra):.0f}"

                if letra != " ":
                    pena = Arco(ponto)
                    glifos[mapa[ord(letra)]].draw(pena)
                    d = "".join(pena.d)
                    classe = ' class="destaque"' if destaque else ""
                    letras.append(
                        f'<g{classe} style="--n: {n}">'
                        f'<path class="lado" d="{d}" /><path d="{d}" /></g>'
                    )
                    n += 1
                x += avanco(letra) * escala
    return (
        f'<svg class="letreiro" viewBox="0 0 {LARGURA} {caixa}" aria-hidden="true">'
        f'{"".join(letras)}</svg>'
    )


pagina = Path(__file__).parent.parent / "index.html"
html = pagina.read_text(encoding="utf-8")
for nome, titulo in TITULOS.items():
    html, n = re.subn(
        rf"(<!-- {nome}:início -->).*?(<!-- {nome}:fim -->)",
        lambda m: m[1] + desenhar(**titulo) + m[2],
        html,
        flags=re.S,
    )
    assert n == 1, f"marcadores de {nome} não encontrados em index.html"
pagina.write_text(html, encoding="utf-8", newline="\n")
