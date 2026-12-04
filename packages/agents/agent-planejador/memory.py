"""Memória de preferências LinUCB, exportável pelo consumidor; sem persistência."""
from .tools.personalizacao_ml.preferencias_linucb import BanditLinUCB


class MemoriaPreferencias:
    def __init__(self, bandit: BanditLinUCB):
        self._bandit = bandit

    def exportar(self) -> dict:
        return self._bandit.exportar_estado()

    def restaurar(self, estado: dict | None) -> None:
        self._bandit.carregar_estado(estado)
