from datetime import timedelta
from uuid import uuid4

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from ..models import SessaoPlanejador
from .cipher import abrir_sessao, selar_sessao
from .errors import ConflitoSessao, PlanejadorIndisponivel, SessaoNaoEncontrada


class DjangoSessaoRepository:
    def _escopo(self, owner_id):
        return SessaoPlanejador.objects.filter(usuario_id=owner_id, expira_em__gt=timezone.now())

    def _cifrar(self, payload, sessao_id, owner_id):
        ciphertext = selar_sessao(payload, sessao_id=sessao_id, owner_id=owner_id)
        if len(ciphertext) > settings.PLANEJADOR_MAX_BYTES_SESSAO:
            raise PlanejadorIndisponivel()
        return ciphertext

    def criar(self, owner_id, payload):
        sessao_id = uuid4()
        ciphertext = self._cifrar(payload, sessao_id, owner_id)
        with transaction.atomic():
            get_user_model().objects.select_for_update().get(pk=owner_id)
            SessaoPlanejador.objects.filter(usuario_id=owner_id, expira_em__lte=timezone.now()).delete()
            if self._escopo(owner_id).count() >= settings.PLANEJADOR_MAX_SESSOES_USUARIO:
                raise ConflitoSessao()
            return SessaoPlanejador.objects.create(
                id=sessao_id, usuario_id=owner_id, conteudo_cifrado=ciphertext,
                expira_em=timezone.now() + timedelta(hours=settings.PLANEJADOR_TTL_HORAS),
            )

    def obter(self, owner_id, sessao_id):
        try:
            registro = self._escopo(owner_id).get(pk=sessao_id)
        except SessaoPlanejador.DoesNotExist:
            raise SessaoNaoEncontrada() from None
        try:
            payload = abrir_sessao(registro.conteudo_cifrado, sessao_id=registro.pk, owner_id=owner_id)
        except ValueError:
            raise PlanejadorIndisponivel() from None
        return registro, payload

    def salvar(self, registro, payload):
        ciphertext = self._cifrar(payload, registro.pk, registro.usuario_id)
        atualizado = self._escopo(registro.usuario_id).filter(pk=registro.pk, versao=registro.versao).update(
            conteudo_cifrado=ciphertext, versao=F("versao") + 1,
        )
        if not atualizado:
            raise ConflitoSessao()
        registro.versao += 1

    def excluir(self, owner_id, sessao_id, versao):
        atual = self._escopo(owner_id).filter(pk=sessao_id).values_list("versao", flat=True).first()
        if atual is None:
            raise SessaoNaoEncontrada()
        if type(versao) is not int or atual != versao:
            raise ConflitoSessao()
        removidos, _ = self._escopo(owner_id).filter(pk=sessao_id, versao=versao).delete()
        if not removidos:
            raise ConflitoSessao()
