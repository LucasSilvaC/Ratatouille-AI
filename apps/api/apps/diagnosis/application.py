"""Casos de uso do questionário; não dependem do Django."""

from .registration import Registration, RegistrationRepository


class SubmitRegistration:
    def __init__(self, repository: RegistrationRepository):
        self._repository = repository

    def execute(self, owner_id, payload):
        with self._repository.transaction():
            registration = Registration(self._repository.questions(), payload)
            return self._repository.save(owner_id, registration)
