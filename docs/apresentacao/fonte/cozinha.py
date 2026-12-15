"""Gera ../assets/cozinha-dados.js: foto da cozinha, ramos e mapa de luz, embutidos em base64.

Embutir é necessário porque o navegador não deixa o WebGL ler imagens de file://.
Uso, na raiz do repositório: python apresentacao/fonte/cozinha.py (requer Pillow).

Mapa (coordenadas da foto, 1536 x 1024, reduzido à metade):
  R = luz da parede sem o rejunte (mediana); G = quanto a sombra se move; B = quanto a folhagem se move.
"""

import base64
import io
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

RAIZ = Path(__file__).resolve().parents[2]
ORIGEM = RAIZ / "apps/web/public/illustrations"
TAM = (1536, 1024)


def pintar(formas, desfoque):
    mapa = Image.new("L", TAM, 0)
    d = ImageDraw.Draw(mapa)
    for tipo, pontos, valor in formas:
        getattr(d, tipo)(pontos, fill=valor)
    return mapa.filter(ImageFilter.GaussianBlur(desfoque))


foto = Image.open(ORIGEM / "auth-kitchen-base.webp").convert("RGB")
luz = foto.convert("L").filter(ImageFilter.MedianFilter(21)).filter(ImageFilter.GaussianBlur(2))

sombra = pintar(
    [
        ("rectangle", (215, 60, 1130, 870), 110),  # feixes da janela: quase parados
        ("polygon", [(250, 190), (460, 150), (520, 40), (740, 30), (720, 260), (540, 500), (400, 470), (270, 400)], 255),
        ("polygon", [(120, 450), (420, 460), (500, 560), (500, 900), (120, 940)], 0),  # talheres, pote e a sombra deles
        ("polygon", [(0, 0), (640, 0), (630, 60), (500, 80), (430, 145), (320, 150), (260, 215), (0, 240)], 0),
    ],
    22,
)
folhas = pintar(
    [
        ("polygon", [(130, 0), (630, 0), (610, 50), (510, 70), (440, 130), (320, 140), (250, 190), (130, 140)], 150),
        ("polygon", [(1370, 50), (1536, 50), (1536, 180), (1440, 235), (1390, 190)], 120),
        *[("rectangle", c, 255) for c in ((0, 40, 22, 1000), (64, 100, 98, 1000))],  # jardim atrás dos vidros
    ],
    7,
)
mapa = Image.merge("RGB", (luz, sombra, folhas)).resize((768, 512), Image.LANCZOS)


def uri(dados, tipo):
    return f"data:image/{tipo};base64,{base64.b64encode(dados).decode()}"


buf = io.BytesIO()
mapa.save(buf, "PNG", optimize=True)
itens = {
    "foto": uri((ORIGEM / "auth-kitchen-base.webp").read_bytes(), "webp"),
    "mapa": uri(buf.getvalue(), "png"),
}
saida = "// Gerado por fonte/cozinha.py.\nwindow.COZINHA = {\n"
saida += "".join(f'  {k}: "{v}",\n' for k, v in itens.items()) + "};\n"
(RAIZ / "apresentacao/assets/cozinha-dados.js").write_text(saida, encoding="utf-8", newline="\n")
print(f"{len(saida) / 1024:.0f} KB")
