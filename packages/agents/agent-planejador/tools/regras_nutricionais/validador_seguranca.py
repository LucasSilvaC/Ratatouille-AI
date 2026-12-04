"""Política determinística de segurança alimentar (trava de restrições, aversões e sódio)."""
from __future__ import annotations

import re
from collections.abc import Mapping, Sequence

from .restricoes_alimentares import RESTRICAO, _norm as sem_acento, par_proibido, tipos_do_alimento, validar_entrada
from .restricoes_alimentares import vetar_por_alergia_leite

SODIO_VETO = 1.25


def eh_frito(nome_alimento: str) -> bool:
    """Indica se o nome do alimento sugere preparo frito."""
    return "frit" in sem_acento(nome_alimento)


class GuardiaoRestricoes:
    """Aplica vetos determinísticos por restrição alimentar, aversão, mistura proibida e sódio."""

    def __init__(
        self,
        restricoes: Sequence[str] = (),
        nao_gosta: Sequence[str] = (),
        nao_misturar: Sequence[Sequence[str]] = (),
    ) -> None:
        self.restricoes, self.nao_misturar = validar_entrada(restricoes, nao_misturar)
        self.nao_gosta = [sem_acento(termo).replace("_", " ") for termo in nao_gosta if termo]

    def verificar_item(self, item: Mapping | object) -> str | None:
        """Retorna o motivo do veto para um único alimento, ou None se permitido."""
        nome_normalizado = sem_acento(item["descricao"])
        if "alergia_leite" in self.restricoes and vetar_por_alergia_leite(item, nome_normalizado):
            return "restrição: alergia_leite"
        for restricao in self.restricoes:
            if restricao == "alergia_leite":
                continue
            coluna_tbca, valor_exigido, padrao_proibido = RESTRICAO.get(restricao, (None, None, None))
            if coluna_tbca and coluna_tbca in item.index and int(item[coluna_tbca]) != valor_exigido:
                return f"restrição: {restricao}"
            if padrao_proibido and re.search(padrao_proibido, nome_normalizado):
                return f"restrição: {restricao}"

        id_base_normalizado = sem_acento(item.get("id_base", "") or "").replace("_", " ")
        ids_base = id_base_normalizado.split("|")
        for termo_rejeitado in self.nao_gosta:
            # Palavra inteira no início evita falsos positivos (ex.: "ostra" não veta "amostras").
            if re.search(r"\b" + re.escape(termo_rejeitado), nome_normalizado) or termo_rejeitado in ids_base:
                return f"não gosta: {termo_rejeitado}"

        if self.nao_misturar:
            par_vetado = par_proibido(tipos_do_alimento(nome_normalizado, item), self.nao_misturar)
            if par_vetado:
                return f"não misturar: {par_vetado[0]} e {par_vetado[1]}"
        return None

    def verificar_combinacao(
        self,
        codigos_alimentos: Sequence[str],
        sodio_mg: float,
        limite_sodio_mg: float,
        vetos_por_codigo: Mapping[str, str | None],
        tipos_por_codigo: Mapping[str, set[str]],
    ) -> str | None:
        """Retorna o motivo do veto para uma combinação completa de refeição, ou None."""
        veto_individual = next(
            (vetos_por_codigo[codigo] for codigo in codigos_alimentos if vetos_por_codigo.get(codigo)),
            None,
        )
        if veto_individual is not None:
            return veto_individual

        if tipos_por_codigo:
            tipos_presentes = set().union(*(tipos_por_codigo.get(codigo, set()) for codigo in codigos_alimentos))
            par_vetado = par_proibido(tipos_presentes, self.nao_misturar)
            if par_vetado:
                return f"não misturar: {par_vetado[0]} e {par_vetado[1]}"

        if sodio_mg > SODIO_VETO * limite_sodio_mg:
            return f"sódio acima de {SODIO_VETO:g} × o limite da refeição ({limite_sodio_mg:.0f} mg)"
        return None
