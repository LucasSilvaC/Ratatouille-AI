"""Define os modelos do ORM, suas tabelas, relações e restrições de integridade."""

from uuid import uuid4
import json

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinLengthValidator
from django.db import models
from django.db.models.functions import Lower
from django.db.models.functions import Length
from django.db.models.lookups import Exact
from django.utils import timezone

from .diagnosis.sealed_responses import SealedResponse, SealedResponseField, seal_response
from .diagnosis.domain import QUESTION_TYPES


UUID_PATTERN = r"^[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}$"


class SessaoPlanejador(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sessoes_planejador")
    versao = models.PositiveIntegerField(default=1)
    conteudo_cifrado = models.TextField()
    criada_em = models.DateTimeField(auto_now_add=True)
    expira_em = models.DateTimeField(db_index=True)

    class Meta:
        db_table = "planejador_sessoes"


class PerfilPlanejador(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="perfil_planejador",
    )
    versao = models.PositiveIntegerField(default=1)
    restricoes_versao = models.PositiveIntegerField(default=1)
    sessao_ativa = models.ForeignKey(
        SessaoPlanejador, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
    )
    status_guardiao = models.CharField(max_length=16)
    conteudo_cifrado = models.TextField()
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "planejador_perfis"


class PlanejamentoDiario(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="planejamentos_diarios",
    )
    data = models.DateField()
    versao = models.PositiveIntegerField(default=1)
    perfil_versao = models.PositiveIntegerField(default=1)
    regiao = models.CharField(max_length=32)
    energia_dia_kcal = models.FloatField()
    metodo_energia = models.CharField(max_length=16)
    conteudo_cifrado = models.TextField()
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "planejamentos_diarios"
        indexes = [models.Index(fields=["usuario", "data"], name="idx_pd_usuario_data")]
        constraints = [
            models.UniqueConstraint(
                fields=("usuario", "data"), name="planejamento_diario_usuario_data_unico",
            )
        ]


def novo_uuid():
    return str(uuid4())


class Classe(models.Model):
    id = models.AutoField(primary_key=True)
    nome = models.TextField(unique=True)

    class Meta:
        db_table = "classes"


class Alimento(models.Model):
    codigo = models.CharField(
        max_length=6, primary_key=True, validators=[MinLengthValidator(6)]
    )
    descricao = models.TextField()
    classe = models.ForeignKey(Classe, on_delete=models.PROTECT, db_index=False)

    class Meta:
        db_table = "alimento"
        indexes = [models.Index(fields=["classe"], name="idx_alimentos_classe")]
        constraints = [
            models.CheckConstraint(
                condition=Exact(Length("codigo"), 6), name="alimento_codigo_seis"
            )
        ]


class Nutriente(models.Model):
    id = models.AutoField(primary_key=True)
    componente = models.TextField()
    unidade = models.TextField()

    class Meta:
        db_table = "nutriente"
        unique_together = (("componente", "unidade"),)


class AlimentoNutriente(models.Model):
    # O catálogo admite mais de uma medição para o mesmo par.
    id = models.AutoField(primary_key=True)
    alimento = models.ForeignKey(
        Alimento, on_delete=models.PROTECT, db_column="alimento_codigo", db_index=False
    )
    nutriente = models.ForeignKey(Nutriente, on_delete=models.PROTECT, db_index=False)
    valor_numerico = models.FloatField(null=True)

    class Meta:
        db_table = "alimento_nutrientes"
        indexes = [
            models.Index(fields=["alimento"], name="idx_an_alimento"),
            models.Index(
                fields=["nutriente", "valor_numerico"], name="idx_an_nutriente_valor"
            ),
        ]


class AlimentoClassificacao(models.Model):
    alimento = models.OneToOneField(Alimento, on_delete=models.PROTECT, primary_key=True)
    grupo_tbca = models.TextField()
    nova = models.PositiveSmallIntegerField()
    nutriscore = models.CharField(max_length=1, blank=True)
    id_base = models.TextField(blank=True)
    # Nas marcações importadas, 0 significa não detectado pelo classificador.
    marcacoes = models.JSONField(default=dict)

    class Meta:
        db_table = "alimento_classificacao"


class DespensaPlanejador(models.Model):
    alimento = models.ForeignKey(AlimentoClassificacao, on_delete=models.PROTECT)
    regiao = models.CharField(max_length=32)
    refeicao = models.CharField(max_length=32)
    grupo = models.CharField(max_length=32)
    camada = models.CharField(max_length=16)
    vezes = models.PositiveIntegerField()
    porcao_g = models.FloatField()
    rank = models.PositiveIntegerField(null=True)

    class Meta:
        db_table = "despensa_planejador"
        constraints = [
            models.UniqueConstraint(
                fields=("regiao", "refeicao", "grupo", "camada", "alimento"),
                name="despensa_contexto_alimento_unico",
            )
        ]


class Pergunta(models.Model):
    id = models.TextField(primary_key=True, default=novo_uuid, editable=False)
    pergunta = models.TextField()
    opcoes = models.JSONField(default=list, blank=True)
    aceita_texto_livre = models.BooleanField(default=False)
    codigo = models.CharField(max_length=100, unique=True, null=True, blank=True)
    tipo = models.CharField(max_length=20, blank=True, default="",
                            choices=[(value, value) for value in QUESTION_TYPES])
    grupo = models.CharField(max_length=40, blank=True, default="")
    ordem = models.PositiveSmallIntegerField(default=0)
    obrigatoria = models.BooleanField(default=False)
    unidade = models.CharField(max_length=20, blank=True, default="")
    texto_maximo = models.PositiveSmallIntegerField(default=500)
    texto_minimo = models.PositiveSmallIntegerField(default=1)
    numero_minimo = models.FloatField(null=True, blank=True)
    numero_maximo = models.FloatField(null=True, blank=True)
    casas_decimais = models.PositiveSmallIntegerField(null=True, blank=True)
    escolhas_minimas = models.PositiveSmallIntegerField(default=0)
    escolhas_maximas = models.PositiveSmallIntegerField(null=True, blank=True)
    valor_padrao = models.JSONField(null=True, blank=True)

    def contract(self):
        from .diagnosis.domain import QuestionContract, option_values

        return QuestionContract(
            codigo=self.codigo,
            tipo=self.tipo or ("texto" if self.aceita_texto_livre else "escolha_unica"),
            opcoes=option_values(self.opcoes),
            **{name: getattr(self, name) for name in (
                "texto_maximo", "texto_minimo", "numero_minimo", "numero_maximo", "casas_decimais",
                "escolhas_minimas", "escolhas_maximas",
            )},
        )

    class Meta:
        db_table = "perguntas"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(id__regex=UUID_PATTERN), name="pergunta_uuid_valido"
            )
        ]


class Resposta(models.Model):
    id = models.TextField(primary_key=True, default=novo_uuid, editable=False)
    resposta = SealedResponseField()
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, db_index=False)
    pergunta = models.ForeignKey(Pergunta, on_delete=models.PROTECT, db_index=False)
    criada_em = models.DateTimeField(default=timezone.now, editable=False, db_index=True)
    formato = models.CharField(max_length=12, default="texto-v1", editable=False)

    def save(self, *args, **kwargs):
        if not isinstance(self.resposta, SealedResponse):
            from .diagnosis.domain import TypedAnswer

            if isinstance(self.resposta, TypedAnswer):
                self.resposta = json.dumps(self.resposta.to_json_value(), ensure_ascii=False,
                                          separators=(",", ":"), allow_nan=False)
                self.formato = "json-v1"
            else:
                self.formato = "texto-v1"
            self.resposta = seal_response(
                self.resposta, answer_id=self.pk, owner_id=self.usuario_id,
                question_id=self.pergunta_id,
            )
            if kwargs.get("update_fields"):
                kwargs["update_fields"] = set(kwargs["update_fields"]) | {"resposta", "formato"}
        return super().save(*args, **kwargs)

    class Meta:
        db_table = "respostas"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(id__regex=UUID_PATTERN), name="resposta_uuid_valido"
            )
        ]
        indexes = [
            models.Index(fields=["usuario"], name="idx_respostas_usuario"),
            models.Index(fields=["pergunta"], name="idx_respostas_pergunta"),
        ]


class User(AbstractUser):
    id = models.AutoField(primary_key=True)
    email_confirmado = models.EmailField(blank=True, default="", editable=False)
    nome = models.TextField(blank=True, default="")
    idade = models.IntegerField(null=True, blank=True)
    genero = models.TextField(null=True, blank=True)
    peso = models.FloatField(null=True, blank=True)
    altura = models.FloatField(null=True, blank=True)
    disposicao = models.FloatField(null=True, blank=True)

    class Meta:
        db_table = "auth_user"
        constraints = [
            models.UniqueConstraint(
                Lower("email_confirmado"), condition=~models.Q(email_confirmado=""),
                name="usuario_email_confirmado_unico",
            ),
            models.CheckConstraint(condition=models.Q(idade__gte=0), name="usuario_idade_valida"),
            models.CheckConstraint(condition=models.Q(peso__gt=0), name="usuario_peso_valido"),
            models.CheckConstraint(condition=models.Q(altura__gt=0), name="usuario_altura_valida"),
        ]
