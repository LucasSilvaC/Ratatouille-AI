from copy import deepcopy
from numbers import Real
import re

import numpy as np

from .classificador_alimentos import normalizar_texto

MAX_PEDIDOS = 30
NIVEL_MAX_VER_MENOS = 3
PENALIDADE_VER_MENOS = 0.4
PREFERENCIAS = "_preferencias"
TERMO_VALIDO = re.compile(r"[a-z][a-z \-]{1,39}")
CRITERIOS = {
    "frituras": (None, r"\bfrit"),
    "ultraprocessados": (("nova", 4), None),
    "embutidos": (None, r"linguica|salsicha|presunto|mortadela|calabresa|salame|\bbacon"),
}


def termo_alimento(termo):
    if not isinstance(termo, str):
        raise ValueError("termo inválido: informe o nome de um alimento")
    normalizado = " ".join(normalizar_texto(termo).replace("_", " ").split())
    if not TERMO_VALIDO.fullmatch(normalizado):
        raise ValueError("termo inválido: use de 2 a 40 letras, espaços ou hífens")
    return normalizado


def cita_alimento(termo, nome, id_base=""):
    return bool(re.search(r"\b" + re.escape(termo), nome)) or termo in id_base.split("|")


class PreferenciasAlimentares:
    def __init__(self):
        self.evitar = {}
        self.criterios = {}
        self.ver_menos = {}

    def excluir_criterio(self, criterio, motivo=None, fonte=None):
        if not isinstance(criterio, str) or criterio not in CRITERIOS:
            raise ValueError(f"critério desconhecido: {criterio}")
        pedido = {
            "criterio": criterio, "motivo": str(motivo) if motivo else "orientação do Guardião",
            **({"fonte": str(fonte)} if fonte else {}),
        }
        self.criterios[criterio] = pedido
        return deepcopy(pedido)

    def evitar_alimento(self, termo, motivo=None, origem="conversa", fonte=None):
        if origem not in {"conversa", "guardiao"}:
            raise ValueError("origem deve ser conversa ou guardiao")
        termo = termo_alimento(termo)
        atual = self.evitar.get(termo)
        if atual and atual["origem"] == "guardiao" and origem == "conversa":
            return deepcopy(atual)
        if atual is None and len(self.evitar) >= MAX_PEDIDOS:
            raise ValueError(f"no máximo {MAX_PEDIDOS} alimentos a evitar")
        pedido = {
            "termo": termo, "origem": origem,
            "motivo": str(motivo) if motivo else (
                "pedido na conversa" if origem == "conversa" else "orientação do Guardião"
            ),
            **({"fonte": str(fonte)} if fonte else {}),
        }
        self.evitar[termo] = pedido
        self.ver_menos.pop(termo, None)
        return deepcopy(pedido)

    def preferir_menos(self, termo):
        termo = termo_alimento(termo)
        if termo in self.evitar:
            return {"termo": termo, "nivel": 0, "ja_evitado": True}
        if termo not in self.ver_menos and len(self.ver_menos) >= MAX_PEDIDOS:
            raise ValueError(f"no máximo {MAX_PEDIDOS} alimentos para ver menos")
        nivel = min(self.ver_menos.get(termo, {}).get("nivel", 0) + 1, NIVEL_MAX_VER_MENOS)
        self.ver_menos[termo] = {"termo": termo, "nivel": nivel}
        return deepcopy(self.ver_menos[termo])

    def penalidades(self, opcoes):
        return np.array([
            PENALIDADE_VER_MENOS * sum(
                pedido["nivel"] for pedido in self.ver_menos.values()
                for item in itens if cita_alimento(
                    pedido["termo"], normalizar_texto(item["alimento"]),
                    normalizar_texto(item.get("id_base", "") or "").replace("_", " "),
                )
            ) for itens in opcoes
        ])

    def verificar_item(self, item):
        nome = normalizar_texto(item["descricao"])
        id_base = normalizar_texto(item.get("id_base", "") or "").replace("_", " ")
        for termo, pedido in self.evitar.items():
            if cita_alimento(termo, nome, id_base):
                if pedido["origem"] == "guardiao":
                    return f"orientação de saúde ({pedido['motivo']}): {termo}"
                return f"pediu para evitar: {termo}"
        for criterio, pedido in self.criterios.items():
            coluna, padrao = CRITERIOS[criterio]
            valor = item.get(coluna[0]) if coluna else None
            corresponde_coluna = coluna and isinstance(valor, Real) and not isinstance(valor, bool) and valor == coluna[1]
            if corresponde_coluna or (padrao and re.search(padrao, nome)):
                return f"orientação de saúde ({pedido['motivo']}): sem {criterio}"
        return None

    def preferencias(self):
        return deepcopy({"evitar": list(self.evitar.values()), "ver_menos": list(self.ver_menos.values()),
                         "criterios_excluidos": list(self.criterios.values())})

    def exportar(self):
        return {
            "evitar": [pedido["termo"] for pedido in self.evitar.values() if pedido["origem"] == "conversa"],
            "ver_menos": {termo: pedido["nivel"] for termo, pedido in self.ver_menos.items()},
        }

    def restaurar(self, estado):
        if not isinstance(estado, dict) or set(estado) != {"evitar", "ver_menos"}:
            raise ValueError("preferências inválidas")
        evitar, ver_menos = estado["evitar"], estado["ver_menos"]
        if not isinstance(evitar, list) or not isinstance(ver_menos, dict):
            raise ValueError("preferências inválidas")
        if len(evitar) > MAX_PEDIDOS or len(ver_menos) > MAX_PEDIDOS:
            raise ValueError("preferências excedem o limite de pedidos")
        for termo in evitar:
            self.evitar_alimento(termo)
        for termo, nivel in ver_menos.items():
            if type(nivel) is not int or not 1 <= nivel <= NIVEL_MAX_VER_MENOS:
                raise ValueError("nível de preferência inválido")
            for _ in range(nivel):
                self.preferir_menos(termo)
