"""Seleção de opções variadas com garantia opcional de novidade para exploração."""
from __future__ import annotations

from collections.abc import Sequence

CRITERIOS_DIVERSIDADE = (
    (2, True, True, True),
    (2, True, True, False),
    (2, True, False, True),
    (2, True, False, False),
    (2, False, False, True),
    (2, False, False, False),
    (1, False, False, False),
    (0, False, False, False),
)


def selecionar_opcoes_variadas(
    indices_ordenados: Sequence[int],
    codigos_por_combinacao: Sequence[frozenset[str] | set[str]],
    subtipos_proteina: Sequence[str],
    codigos_carboidrato: Sequence[str],
    flags_novidade: Sequence[bool],
    quantidade: int = 3,
    garantir_novidade: bool = True,
    proteinas_do_dia: Sequence[str] = (),
) -> list[int]:
    """Seleciona até `quantidade` índices priorizando diversidade de alimentos e uma novidade."""
    indices_selecionados: list[int] = []
    ja_exibidas = set(proteinas_do_dia)

    for minimo_itens_distintos, exigir_proteina_distinta, exigir_nova_no_dia, exigir_carboidrato_distinto in CRITERIOS_DIVERSIDADE:
        for indice in indices_ordenados:
            if len(indices_selecionados) == quantidade:
                break
            if indice in indices_selecionados or (exigir_nova_no_dia and subtipos_proteina[indice] in ja_exibidas):
                continue
            atende_diversidade = all(
                len(codigos_por_combinacao[indice] - codigos_por_combinacao[selecionado]) >= minimo_itens_distintos
                and (not exigir_proteina_distinta or subtipos_proteina[indice] != subtipos_proteina[selecionado])
                and (not exigir_carboidrato_distinto or codigos_carboidrato[indice] != codigos_carboidrato[selecionado])
                for selecionado in indices_selecionados
            )
            if atende_diversidade:
                indices_selecionados.append(int(indice))

    tem_novidade_disponivel = any(flags_novidade)
    ja_tem_novidade = any(flags_novidade[indice] for indice in indices_selecionados)
    if garantir_novidade and len(indices_selecionados) == quantidade and not ja_tem_novidade and tem_novidade_disponivel:
        indices_base = indices_selecionados[:-1]
        for minimo_itens_distintos in (2, 1, 0):
            candidato_novidade = next(
                (
                    int(indice)
                    for indice in indices_ordenados
                    if flags_novidade[indice]
                    and indice not in indices_base
                    and all(
                        len(codigos_por_combinacao[indice] - codigos_por_combinacao[base]) >= minimo_itens_distintos
                        for base in indices_base
                    )
                ),
                None,
            )
            if candidato_novidade is not None:
                indices_selecionados = indices_base + [candidato_novidade]
                break

    return indices_selecionados
