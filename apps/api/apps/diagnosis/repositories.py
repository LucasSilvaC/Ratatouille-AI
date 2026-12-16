"""Adaptador ORM: bloqueio de contratos e persistência atômica cifrada."""

from django.db import transaction

from ..models import Pergunta, Resposta
from .registration import Registration, RegistrationQuestion
from .registration import REGISTRATION_FIELDS
from .catalog import question_code


def answer_metadata(answer):
    return {"id": answer.pk, "pergunta": answer.pergunta_id,
            "usuario": answer.usuario_id, "criada_em": answer.criada_em}


class DjangoRegistrationRepository:
    def transaction(self):
        return transaction.atomic()

    def questions(self):
        questions = list(Pergunta.objects.select_for_update().filter(
            codigo__in=[question_code(field) for field in REGISTRATION_FIELDS]).order_by("id"))
        return tuple(RegistrationQuestion(
            question.pk, question.codigo.split(".")[1], question.contract(), question.obrigatoria,
        ) for question in questions)

    def save(self, owner_id, registration: Registration):
        answers = []
        for question_id, value in registration.answers():
            answer = Resposta.objects.create(usuario_id=owner_id, pergunta_id=question_id, resposta=value)
            answers.append(answer_metadata(answer))
        return answers
