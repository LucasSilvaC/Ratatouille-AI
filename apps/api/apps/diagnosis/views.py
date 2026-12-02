"""Atende perguntas e limita cada resposta ao usuário que a criou."""

from django.db import transaction
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics, permissions
from rest_framework.filters import SearchFilter
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.parsers import JSONParser
from rest_framework.exceptions import APIException, ValidationError
from drf_spectacular.utils import extend_schema

from ..models import Pergunta, Resposta
from .serializers import CadastroResultSerializer, PerguntaSerializer, RespostaSerializer
from ..mixins import ProtectedDeleteMixin
from ..pagination import CatalogPagination
from ..permissions import StaffWritePermission
from .application import SubmitRegistration
from .repositories import DjangoRegistrationRepository
from .registration import InvalidRegistration, RegistrationUnavailable
from .schema import registration_schema


class PerguntaListCreateView(generics.ListCreateAPIView):
    queryset = Pergunta.objects.order_by("ordem", "id")
    serializer_class = PerguntaSerializer
    permission_classes = (StaffWritePermission,)
    pagination_class = CatalogPagination
    filter_backends = (SearchFilter,)
    search_fields = ("pergunta",)


class PerguntaDetailView(ProtectedDeleteMixin, generics.RetrieveUpdateDestroyAPIView):
    queryset = Pergunta.objects.all()
    serializer_class = PerguntaSerializer
    permission_classes = (StaffWritePermission,)

    def get_queryset(self):
        queryset = super().get_queryset()
        return queryset.select_for_update() if self.request.method in {"PUT", "PATCH"} else queryset

    @transaction.atomic
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)


class RespostaOwnerMixin:
    # O Swagger identifica o modelo pelo queryset vazio, sem consultar respostas.
    queryset = Resposta.objects.none()
    serializer_class = RespostaSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_queryset(self):
        # Lista e detalhe partem do escopo do autor antes de procurar registros.
        return Resposta.objects.filter(usuario=self.request.user).order_by("id")


@method_decorator(never_cache, name="dispatch")
class RespostaListCreateView(RespostaOwnerMixin, generics.ListCreateAPIView):
    pagination_class = CatalogPagination
    filter_backends = (DjangoFilterBackend,)
    filterset_fields = ("pergunta",)

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    def perform_create(self, serializer):
        # O autor vem da autenticação, independentemente do corpo da requisição.
        serializer.save(usuario=self.request.user)


@method_decorator(never_cache, name="dispatch")
class RespostaDetailView(RespostaOwnerMixin, generics.RetrieveUpdateDestroyAPIView):
    def get_queryset(self):
        queryset = super().get_queryset()
        return queryset.select_for_update() if self.request.method in {"PUT", "PATCH"} else queryset

    @transaction.atomic
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)


@method_decorator(never_cache, name="dispatch")
class CadastroView(APIView):
    permission_classes = (permissions.IsAuthenticated,)
    parser_classes = (JSONParser,)

    @extend_schema(request={"application/json": registration_schema()}, responses={201: CadastroResultSerializer},
                   description="Salva cadastro completo e atômico; não retorna conteúdo das respostas.")
    def post(self, request):
        try:
            metadata = SubmitRegistration(DjangoRegistrationRepository()).execute(request.user.pk, request.data)
        except InvalidRegistration as error:
            raise ValidationError(error.fields) from None
        except RegistrationUnavailable:
            raise QuestionnaireUnavailable() from None
        return Response({"respostas": metadata}, status=201)


class QuestionnaireUnavailable(APIException):
    status_code = 503
    default_detail = "Catálogo indisponível."
    default_code = "service_unavailable"
