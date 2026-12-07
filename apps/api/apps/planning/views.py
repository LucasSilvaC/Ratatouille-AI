"""Transporte autenticado do Planejador pela API Django."""

from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from drf_spectacular.utils import extend_schema
from rest_framework import permissions
from rest_framework.exceptions import APIException, NotFound, ValidationError
from rest_framework.parsers import JSONParser
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .application import (
    ConflitoSessao, EntradaInvalida, PlanejadorIndisponivel,
    PlanejamentoService, SessaoNaoEncontrada,
)
from .serializers import (
    ConfirmacaoSerializer, ConversaResultadoSerializer, ExecutarSerializer,
    ExecucaoResultadoSerializer, MensagemSerializer, NovaSessaoSerializer,
    SessaoSerializer, VersaoSerializer,
)


class SessionConflict(APIException):
    status_code = 409
    default_detail = "A sessão mudou ou atingiu o limite de sessões ativas."
    default_code = "conflict"


class PlannerUnavailable(APIException):
    status_code = 503
    default_detail = "Planejador temporariamente indisponível."
    default_code = "service_unavailable"


@method_decorator(never_cache, name="dispatch")
class PlanejamentoView(APIView):
    permission_classes = (permissions.IsAuthenticated,)
    parser_classes = (JSONParser,)
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "planejamento"

    def validated(self, serializer_class):
        serializer = serializer_class(data=self.request.data)
        serializer.is_valid(raise_exception=True)
        return serializer.validated_data

    def call_service(self, method, **kwargs):
        try:
            return getattr(PlanejamentoService(), method)(self.request.user.pk, **kwargs)
        except SessaoNaoEncontrada:
            raise NotFound() from None
        except ConflitoSessao:
            raise SessionConflict() from None
        except EntradaInvalida:
            raise ValidationError({"non_field_errors": "Entrada inválida."}) from None
        except PlanejadorIndisponivel:
            raise PlannerUnavailable() from None


class SessaoListView(PlanejamentoView):
    @extend_schema(request=NovaSessaoSerializer, responses={201: SessaoSerializer})
    def post(self, request):
        result = self.call_service("criar", **self.validated(NovaSessaoSerializer))
        return Response(result, status=201)


class SessaoDetailView(PlanejamentoView):
    @extend_schema(responses=SessaoSerializer)
    def get(self, request, sessao_id):
        return Response(self.call_service("consultar", sessao_id=sessao_id))

    @extend_schema(request=VersaoSerializer, responses={204: None})
    def delete(self, request, sessao_id):
        self.call_service("excluir", sessao_id=sessao_id, **self.validated(VersaoSerializer))
        return Response(status=204)


class ExecutarView(PlanejamentoView):
    @extend_schema(request=ExecutarSerializer, responses=ExecucaoResultadoSerializer)
    def post(self, request, sessao_id):
        return Response(self.call_service(
            "executar", sessao_id=sessao_id, **self.validated(ExecutarSerializer),
        ))


class MensagemView(PlanejamentoView):
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "planejamento_llm"

    @extend_schema(request=MensagemSerializer, responses=ConversaResultadoSerializer)
    def post(self, request, sessao_id):
        return Response(self.call_service(
            "conversar", sessao_id=sessao_id, **self.validated(MensagemSerializer),
        ))


class ConfirmacaoView(PlanejamentoView):
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "planejamento_llm"

    @extend_schema(request=ConfirmacaoSerializer, responses=ConversaResultadoSerializer)
    def post(self, request, sessao_id):
        return Response(self.call_service(
            "confirmar", sessao_id=sessao_id, **self.validated(ConfirmacaoSerializer),
        ))
