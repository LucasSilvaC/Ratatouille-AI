from copy import deepcopy
from uuid import uuid4

from ..sessao import assinatura_opcoes
from .resultado import AcaoPendente


class Confirmacoes:
    """Guarda um comando fora do contexto LLM, vinculado às opções vigentes."""

    OPERACOES = frozenset({"escolher", "trocar", "novo_dia", "evitar_alimento", "preferir_menos"})

    def __init__(self):
        self._pendente = None

    def propor(self, executor, ferramenta, argumentos):
        if self._pendente is not None:
            raise ValueError("já existe uma ação aguardando confirmação")
        executor.validar(ferramenta, argumentos)
        acao = AcaoPendente(uuid4().hex, ferramenta, deepcopy(argumentos))
        self._pendente = (acao, self._assinatura(executor))
        return deepcopy(acao)

    def consumir(self, identificador, executor):
        if self._pendente is None or self._pendente[0].id != identificador:
            raise ValueError("ação pendente não encontrada ou já consumida")
        acao, assinatura = self._pendente
        self.limpar()
        if assinatura != self._assinatura(executor):
            raise ValueError("as opções ou a sessão mudaram; solicite uma nova ação")
        return acao

    def limpar(self):
        self._pendente = None

    def listar(self):
        if self._pendente is None:
            return ()
        return (deepcopy(self._pendente[0]),)

    def exportar_estado(self):
        if self._pendente is None:
            return None
        acao, assinatura = self._pendente
        return {
            "id": acao.id, "ferramenta": acao.ferramenta,
            "argumentos": deepcopy(acao.argumentos), "assinatura": assinatura,
        }

    def restaurar_estado(self, estado, executor):
        if estado is None:
            self.limpar()
            return
        if not isinstance(estado, dict) or set(estado) != {"id", "ferramenta", "argumentos", "assinatura"}:
            raise ValueError("confirmação inválida")
        if not isinstance(estado["id"], str) or len(estado["id"]) != 32:
            raise ValueError("identificador inválido")
        if estado["ferramenta"] not in self.OPERACOES:
            raise ValueError("operação inválida")
        if executor.agente._snapshot_legado:
            self.limpar()
            executor.agente.avisos.append("Uma confirmação de sessão antiga foi invalidada; solicite uma nova ação.")
            return
        executor.validar(estado["ferramenta"], estado["argumentos"])
        if estado["assinatura"] != self._assinatura(executor):
            raise ValueError("confirmação incompatível com a sessão")
        self._pendente = (
            AcaoPendente(estado["id"], estado["ferramenta"], deepcopy(estado["argumentos"])),
            estado["assinatura"],
        )

    @staticmethod
    def _assinatura(executor):
        return assinatura_opcoes(executor.agente)
