"""Memória de preferências LinUCB, exportável pelo consumidor; sem persistência."""
from .tools.personalizacao_ml.preferencias_linucb import BanditLinUCB
from .tools.regras_nutricionais.preferencias_alimentares import PREFERENCIAS


class MemoriaPreferencias:
    def __init__(self, bandit: BanditLinUCB, preferencias=None):
        self._bandit = bandit
        self._preferencias = preferencias

    def exportar(self) -> dict:
        estado = self._bandit.exportar_estado()
        if self._preferencias is not None:
            pedidos = self._preferencias.exportar()
            if pedidos["evitar"] or pedidos["ver_menos"]:
                estado[PREFERENCIAS] = pedidos
        return estado

    def restaurar(self, estado: dict | None) -> None:
        estado = dict(estado or {})
        pedidos = estado.pop(PREFERENCIAS, None)
        if pedidos is not None:
            if self._preferencias is None:
                raise ValueError("memória sem suporte a preferências explícitas")
            self._preferencias.restaurar(pedidos)
        self._bandit.carregar_estado(estado)
