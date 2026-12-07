from copy import deepcopy

from ..serializacao import para_json


class LimiteHistorico(ValueError):
    pass


class HistoricoConversa:
    """Limita contexto por caracteres JSON e remove somente turnos completos."""

    def __init__(self, fixas, max_turnos=10, max_caracteres=120_000):
        for valor in (max_turnos, max_caracteres):
            if type(valor) is not int or valor < 1:
                raise ValueError("limites do histórico devem ser inteiros positivos")
        self._fixas = deepcopy(fixas)
        self._turnos = []
        self._max_turnos = max_turnos
        self._max_caracteres = max_caracteres
        self._verificar_tamanho()

    def iniciar(self, mensagem):
        self._turnos.append([])
        while len(self._turnos) > self._max_turnos:
            self._turnos.pop(0)
        self.append({"role": "user", "content": mensagem})

    def append(self, mensagem):
        self._turnos[-1].append(deepcopy(mensagem))
        while self._tamanho() > self._max_caracteres and len(self._turnos) > 1:
            self._turnos.pop(0)
        self._verificar_tamanho()

    def mensagens(self):
        return deepcopy(self._fixas + [m for turno in self._turnos for m in turno])

    def exportar_estado(self):
        return {
            "max_turnos": self._max_turnos,
            "max_caracteres": self._max_caracteres,
            "turnos": deepcopy(self._turnos),
        }

    def restaurar_estado(self, estado):
        if not isinstance(estado, dict) or set(estado) != {
            "max_turnos", "max_caracteres", "turnos"
        }:
            raise ValueError("histórico inválido")
        novo = HistoricoConversa(self._fixas, estado["max_turnos"], estado["max_caracteres"])
        turnos = estado["turnos"]
        if not isinstance(turnos, list) or len(turnos) > novo._max_turnos:
            raise ValueError("turnos inválidos")
        for turno in turnos:
            if not isinstance(turno, list) or not turno:
                raise ValueError("turno inválido")
            for mensagem in turno:
                if not isinstance(mensagem, dict) or mensagem.get("role") not in {"user", "assistant", "tool"}:
                    raise ValueError("mensagem inválida")
                if mensagem.get("content") is not None and not isinstance(mensagem["content"], str):
                    raise ValueError("conteúdo inválido")
            if turno[0].get("role") != "user":
                raise ValueError("início de turno inválido")
        novo._turnos = deepcopy(turnos)
        novo._verificar_tamanho()
        self._turnos = novo._turnos
        self._max_turnos = novo._max_turnos
        self._max_caracteres = novo._max_caracteres

    def cancelar_turno(self):
        if self._turnos:
            self._turnos.pop()

    def _tamanho(self):
        return len(para_json(self.mensagens()))

    def _verificar_tamanho(self):
        if self._tamanho() > self._max_caracteres:
            raise LimiteHistorico("contexto excede o limite de caracteres da conversa")
