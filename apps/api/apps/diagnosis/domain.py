"""Invariantes do questionário, independentes de HTTP e persistência."""

from dataclasses import dataclass
from decimal import Decimal
from datetime import date
import math
import re


class InvalidAnswer(ValueError):
    pass


QUESTION_TYPES = ("texto", "numero", "data", "booleano", "escolha_unica", "escolha_multipla")
CONTRACT_FIELDS = ("tipo", "opcoes", "aceita_texto_livre", "codigo", "unidade",
                   "texto_minimo", "texto_maximo", "numero_minimo", "numero_maximo",
                   "casas_decimais", "escolhas_minimas", "escolhas_maximas")


def ensure_contract_editable(before, after, *, answered):
    if answered and any(before.get(field) != after.get(field) for field in CONTRACT_FIELDS):
        raise InvalidAnswer("Pergunta respondida exige novo código para alterar o contrato.")


def option_values(options):
    if not isinstance(options, list) or len(options) > 100:
        raise InvalidAnswer("Envie até 100 opções.")
    values = tuple(_option_value(option) for option in options)
    if len(set(values)) != len(values):
        raise InvalidAnswer("As opções devem ser distintas.")
    return values


def _option_value(option):
    if type(option) is str and 0 < len(option) <= 120:
        return option
    if (isinstance(option, dict) and set(option) == {"valor", "rotulo"}
            and type(option["valor"]) is str and len(option["valor"]) <= 120
            and type(option["rotulo"]) is str and 0 < len(option["rotulo"].strip()) <= 120):
        return option["valor"]
    raise InvalidAnswer("Opção inválida.")


@dataclass(frozen=True)
class QuestionContract:
    tipo: str
    opcoes: tuple = ()
    texto_maximo: int = 500
    texto_minimo: int = 1
    numero_minimo: float | None = None
    numero_maximo: float | None = None
    casas_decimais: int | None = None
    escolhas_minimas: int = 0
    escolhas_maximas: int | None = None
    codigo: str | None = None

    def __post_init__(self):
        if self.tipo not in QUESTION_TYPES:
            raise InvalidAnswer("Tipo de pergunta inválido.")
        if bool(self.opcoes) != self.tipo.startswith("escolha_"):
            raise InvalidAnswer("Defina opções somente para perguntas de escolha.")
        if not 0 <= self.texto_minimo <= self.texto_maximo <= 5000:
            raise InvalidAnswer("Limites de texto inválidos.")
        if any(value is not None and not math.isfinite(value)
               for value in (self.numero_minimo, self.numero_maximo)):
            raise InvalidAnswer("Limites numéricos inválidos.")
        if (self.numero_minimo is not None and self.numero_maximo is not None
                and self.numero_minimo > self.numero_maximo):
            raise InvalidAnswer("Limites numéricos inválidos.")
        if self.casas_decimais is not None and not 0 <= self.casas_decimais <= 6:
            raise InvalidAnswer("Precisão inválida.")
        if self.tipo == "escolha_multipla":
            maximum = len(self.opcoes) if self.escolhas_maximas is None else self.escolhas_maximas
            if not 0 <= self.escolhas_minimas <= maximum <= len(self.opcoes):
                raise InvalidAnswer("Limites de escolhas inválidos.")

    def validate(self, value):
        if self.tipo == "escolha_unica":
            if type(value) is not str or value not in self.opcoes:
                raise InvalidAnswer("Selecione uma das opções da pergunta.")
            return value
        if self.tipo == "booleano":
            if type(value) is not bool:
                raise InvalidAnswer("Envie um booleano.")
            return value
        if self.tipo == "data":
            if type(value) is not str or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
                raise InvalidAnswer("Envie uma data ISO.")
            try:
                birth = date.fromisoformat(value)
            except ValueError:
                raise InvalidAnswer("Envie uma data válida.") from None
            if self.codigo == "cadastro.data_nascimento.v1":
                today = date.today()
                age = today.year - birth.year - ((today.month, today.day) < (birth.month, birth.day))
                if birth > today or age > 120:
                    raise InvalidAnswer("Nascimento fora dos limites.")
            return value
        if self.tipo == "numero":
            if type(value) not in (int, float) or (type(value) is float and not math.isfinite(value)):
                raise InvalidAnswer("Envie um número finito.")
            if self.numero_minimo is not None and value < self.numero_minimo:
                raise InvalidAnswer("Número abaixo do limite.")
            if self.numero_maximo is not None and value > self.numero_maximo:
                raise InvalidAnswer("Número acima do limite.")
            decimal = Decimal(str(value))
            exponent = decimal.as_tuple().exponent
            digits = "".join(str(digit) for digit in decimal.as_tuple().digits)
            trailing_zeros = len(digits) - len(digits.rstrip("0"))
            places = max(0, -exponent - trailing_zeros) if decimal else 0
            if self.casas_decimais is not None and places > self.casas_decimais:
                raise InvalidAnswer("Precisão numérica inválida.")
            return value
        if self.tipo == "escolha_multipla":
            if not isinstance(value, list) or any(type(item) is not str for item in value):
                raise InvalidAnswer("Selecione uma lista de opções.")
            if len(set(value)) != len(value) or any(item not in self.opcoes for item in value):
                raise InvalidAnswer("Selecione opções válidas sem duplicatas.")
            if len(value) < self.escolhas_minimas:
                raise InvalidAnswer("Selecione a quantidade mínima de opções.")
            if self.escolhas_maximas is not None and len(value) > self.escolhas_maximas:
                raise InvalidAnswer("Selecione até o limite de opções.")
            return tuple(value)
        if (type(value) is not str or len(value.strip()) < self.texto_minimo
                or len(value) > self.texto_maximo):
            raise InvalidAnswer("Envie um texto válido dentro do limite.")
        return value


@dataclass(frozen=True, init=False)
class TypedAnswer:
    _value: object

    def __init__(self, contract, value):
        object.__setattr__(self, "_value", contract.validate(value))

    def to_json_value(self):
        return list(self._value) if isinstance(self._value, tuple) else self._value
