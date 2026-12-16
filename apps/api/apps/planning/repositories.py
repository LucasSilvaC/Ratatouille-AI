from datetime import timedelta
from contextlib import contextmanager
from uuid import uuid4

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from ..models import PerfilPlanejador, PlanejamentoDiario, SessaoPlanejador
from .cipher import abrir_documento, abrir_sessao, selar_documento, selar_sessao
from .errors import ConflitoSessao, PlanejadorIndisponivel, SessaoNaoEncontrada
from .policies import validar_politicas_perfil


class DjangoSessaoRepository:
    def _escopo(self, owner_id):
        return SessaoPlanejador.objects.filter(usuario_id=owner_id, expira_em__gt=timezone.now())

    def _cifrar(self, payload, sessao_id, owner_id):
        ciphertext = selar_sessao(payload, sessao_id=sessao_id, owner_id=owner_id)
        if len(ciphertext) > settings.PLANEJADOR_MAX_BYTES_SESSAO:
            raise PlanejadorIndisponivel()
        return ciphertext

    def criar(self, owner_id, payload, *, perfil_versao=None):
        sessao_id = uuid4()
        ciphertext = self._cifrar(payload, sessao_id, owner_id)
        with transaction.atomic():
            get_user_model().objects.select_for_update().get(pk=owner_id)
            if perfil_versao is not None:
                atual = PerfilPlanejador.objects.filter(usuario_id=owner_id).values_list("versao", flat=True).first()
                if (atual or 0) != perfil_versao:
                    raise ConflitoSessao()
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


def _cifrar_documento(payload, *, tipo, registro_id, owner_id):
    ciphertext = selar_documento(payload, tipo=tipo, registro_id=registro_id, owner_id=owner_id)
    if len(ciphertext) > settings.PLANEJADOR_MAX_BYTES_SESSAO:
        raise PlanejadorIndisponivel()
    return ciphertext


class DjangoPerfilRepository:
    @contextmanager
    def proteger_versao(self, owner_id, restricoes_versao, *, versao=None):
        with transaction.atomic():
            get_user_model().objects.select_for_update().get(pk=owner_id)
            registro = PerfilPlanejador.objects.select_for_update().filter(usuario_id=owner_id).first()
            if (
                registro is None
                or registro.status_guardiao == "BLOQUEIA"
                or registro.restricoes_versao != restricoes_versao
                or (versao is not None and registro.versao != versao)
            ):
                raise ConflitoSessao()
            try:
                payload = abrir_documento(
                    registro.conteudo_cifrado, tipo="perfil", registro_id=registro.pk, owner_id=owner_id,
                )
            except ValueError:
                raise PlanejadorIndisponivel() from None
            validar_politicas_perfil(payload)
            yield registro

    def obter_opcional(self, owner_id):
        registro = PerfilPlanejador.objects.filter(usuario_id=owner_id).first()
        if registro is None:
            return None
        try:
            payload = abrir_documento(
                registro.conteudo_cifrado, tipo="perfil", registro_id=registro.pk, owner_id=owner_id,
            )
        except ValueError:
            raise PlanejadorIndisponivel() from None
        return registro, payload

    def salvar(
        self,
        owner_id,
        payload,
        *,
        status_guardiao,
        restricoes_mudaram,
        expected_versao=None,
    ):
        with transaction.atomic():
            get_user_model().objects.select_for_update().get(pk=owner_id)
            registro = PerfilPlanejador.objects.select_for_update().filter(usuario_id=owner_id).first()
            if registro is None:
                if expected_versao not in (None, 0):
                    raise ConflitoSessao()
                perfil_id = uuid4()
                ciphertext = _cifrar_documento(
                    payload, tipo="perfil", registro_id=perfil_id, owner_id=owner_id,
                )
                registro = PerfilPlanejador.objects.create(
                    id=perfil_id,
                    usuario_id=owner_id,
                    versao=1,
                    restricoes_versao=1,
                    status_guardiao=status_guardiao,
                    conteudo_cifrado=ciphertext,
                )
                SessaoPlanejador.objects.filter(usuario_id=owner_id).delete()
                return registro, payload

            if expected_versao is not None and (
                type(expected_versao) is not int or expected_versao != registro.versao
            ):
                raise ConflitoSessao()
            ciphertext = _cifrar_documento(
                payload, tipo="perfil", registro_id=registro.pk, owner_id=owner_id,
            )
            registro.versao += 1
            if restricoes_mudaram:
                registro.restricoes_versao += 1
                SessaoPlanejador.objects.filter(usuario_id=owner_id).delete()
                registro.sessao_ativa_id = None
            registro.status_guardiao = status_guardiao
            registro.conteudo_cifrado = ciphertext
            registro.save(update_fields=[
                "versao", "restricoes_versao", "status_guardiao", "conteudo_cifrado", "atualizado_em",
                "sessao_ativa",
            ])
            return registro, payload

    def atualizar_aprendizado_e_sessao(
        self, owner_id, *, estado_bandit=None, sessao_ativa_id=None,
        limpar_sessao=False, preferencias_mudaram=False,
    ):
        with transaction.atomic():
            registro = PerfilPlanejador.objects.select_for_update().filter(usuario_id=owner_id).first()
            if registro is None:
                return
            try:
                payload = abrir_documento(
                    registro.conteudo_cifrado, tipo="perfil", registro_id=registro.pk, owner_id=owner_id,
                )
            except ValueError:
                raise PlanejadorIndisponivel() from None
            if estado_bandit is not None:
                payload["estado_bandit"] = estado_bandit
            registro.conteudo_cifrado = _cifrar_documento(
                payload, tipo="perfil", registro_id=registro.pk, owner_id=owner_id,
            )
            campos = ["conteudo_cifrado", "atualizado_em"]
            if preferencias_mudaram:
                registro.versao += 1
                registro.restricoes_versao += 1
                campos.extend(["versao", "restricoes_versao"])
                SessaoPlanejador.objects.filter(usuario_id=owner_id).exclude(
                    pk=registro.sessao_ativa_id,
                ).delete()
            if limpar_sessao:
                registro.sessao_ativa_id = None
                campos.append("sessao_ativa")
            elif sessao_ativa_id is not None:
                registro.sessao_ativa_id = sessao_ativa_id
                campos.append("sessao_ativa")
            registro.save(update_fields=campos)


class DjangoPlanejamentoDiarioRepository:
    def _abrir(self, registro, owner_id):
        try:
            return abrir_documento(
                registro.conteudo_cifrado, tipo="plano_diario", registro_id=registro.pk, owner_id=owner_id,
            )
        except ValueError:
            raise PlanejadorIndisponivel() from None

    def listar_intervalo(self, owner_id, inicio, fim):
        registros = PlanejamentoDiario.objects.filter(
            usuario_id=owner_id, data__gte=inicio, data__lte=fim,
        ).order_by("data")
        return [(registro, self._abrir(registro, owner_id)) for registro in registros]

    def obter(self, owner_id, data_dia):
        registro = PlanejamentoDiario.objects.filter(usuario_id=owner_id, data=data_dia).first()
        if registro is None:
            raise SessaoNaoEncontrada()
        return registro, self._abrir(registro, owner_id)

    def salvar_dia_gerado(
        self,
        owner_id,
        *,
        data_dia,
        perfil_versao,
        regiao,
        energia_dia_kcal,
        metodo_energia,
        payload,
    ):
        with transaction.atomic():
            registro = (
                PlanejamentoDiario.objects.select_for_update()
                .filter(usuario_id=owner_id, data=data_dia)
                .first()
            )
            if registro is None:
                dia_id = uuid4()
                ciphertext = _cifrar_documento(
                    payload, tipo="plano_diario", registro_id=dia_id, owner_id=owner_id,
                )
                registro = PlanejamentoDiario.objects.create(
                    id=dia_id,
                    usuario_id=owner_id,
                    data=data_dia,
                    versao=1,
                    perfil_versao=perfil_versao,
                    regiao=regiao,
                    energia_dia_kcal=energia_dia_kcal,
                    metodo_energia=metodo_energia,
                    conteudo_cifrado=ciphertext,
                )
                return registro, payload

            ciphertext = _cifrar_documento(
                payload, tipo="plano_diario", registro_id=registro.pk, owner_id=owner_id,
            )
            registro.versao += 1
            registro.perfil_versao = perfil_versao
            registro.regiao = regiao
            registro.energia_dia_kcal = energia_dia_kcal
            registro.metodo_energia = metodo_energia
            registro.conteudo_cifrado = ciphertext
            registro.save(update_fields=[
                "versao", "perfil_versao", "regiao", "energia_dia_kcal",
                "metodo_energia", "conteudo_cifrado", "atualizado_em",
            ])
            return registro, payload

    def atualizar(self, registro, payload):
        ciphertext = _cifrar_documento(
            payload, tipo="plano_diario", registro_id=registro.pk, owner_id=registro.usuario_id,
        )
        atualizado = PlanejamentoDiario.objects.filter(
            pk=registro.pk, versao=registro.versao,
        ).update(
            conteudo_cifrado=ciphertext,
            versao=F("versao") + 1,
            atualizado_em=timezone.now(),
        )
        if not atualizado:
            raise ConflitoSessao()
        registro.versao += 1

    def excluir(self, owner_id, data_dia, versao):
        atual = (
            PlanejamentoDiario.objects.filter(usuario_id=owner_id, data=data_dia)
            .values_list("versao", flat=True)
            .first()
        )
        if atual is None:
            raise SessaoNaoEncontrada()
        if type(versao) is not int or atual != versao:
            raise ConflitoSessao()
        removidos, _ = PlanejamentoDiario.objects.filter(
            usuario_id=owner_id, data=data_dia, versao=versao,
        ).delete()
        if not removidos:
            raise ConflitoSessao()
