"""Agregado de cadastro e porta de persistência do contexto questionário."""

from dataclasses import dataclass
from typing import Protocol
from contextlib import AbstractContextManager

from .domain import InvalidAnswer, QuestionContract, TypedAnswer


REGISTRATION_FIELDS = ("nome", "pronome", "data_nascimento", "regiao", "altura", "peso",
                       "sexo", "gestante", "amamentando", "pal", "estilo_alimentar", "alergias",
                       "alergia_outra", "intolerancias", "intolerancia_outra", "condicoes_saude",
                       "refeicoes", "nao_gosta")
REQUIRED_FIELDS = frozenset(("data_nascimento", "regiao", "altura", "peso", "sexo", "pal",
                             "estilo_alimentar", "refeicoes"))


class InvalidRegistration(ValueError):
    def __init__(self, fields):
        super().__init__("Cadastro inválido.")
        self.fields = fields


class RegistrationUnavailable(ValueError):
    pass


@dataclass(frozen=True)
class RegistrationQuestion:
    identity: str
    field: str
    contract: QuestionContract
    required: bool


@dataclass(frozen=True, init=False)
class Registration:
    _answers: tuple

    def __init__(self, questions, payload):
        if type(payload) is not dict or set(payload) - set(REGISTRATION_FIELDS):
            raise InvalidRegistration({"non_field_errors": "Campos desconhecidos ou objeto inválido."})
        if {question.field for question in questions} != set(REGISTRATION_FIELDS):
            raise RegistrationUnavailable("Catálogo de cadastro incompleto.")
        values = {"gestante": False, "amamentando": False,
                  "alergias": [], "intolerancias": [], "condicoes_saude": [], **payload}
        answers, errors = [], {}
        for question in questions:
            self._validate_question(question, values, answers, errors)
        if values.get("sexo") == "M" and (values.get("gestante") is True or values.get("amamentando") is True):
            errors["sexo"] = "Combinação de respostas inválida."
        if errors:
            raise InvalidRegistration(errors)
        object.__setattr__(self, "_answers", tuple(answers))

    @staticmethod
    def _validate_question(question, values, answers, errors):
        if question.field not in values:
            if question.required or question.field in REQUIRED_FIELDS:
                errors[question.field] = "Campo obrigatório."
            return
        try:
            answers.append((question.identity, TypedAnswer(question.contract, values[question.field])))
        except InvalidAnswer as error:
            errors[question.field] = str(error)

    def answers(self):
        return self._answers


class RegistrationRepository(Protocol):
    def transaction(self) -> AbstractContextManager: ...

    def questions(self) -> tuple[RegistrationQuestion, ...]: ...

    def save(self, owner_id: int, registration: Registration) -> list[dict]: ...
