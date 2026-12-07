"""Contratos HTTP do planejamento, separados do motor nutricional."""

from rest_framework import serializers
from ratatouille_agents.agents.planejador.tools.catalogo import listar_ferramentas


class StrictSerializer(serializers.Serializer):
    def to_internal_value(self, data):
        if isinstance(data, dict) and set(data) - set(self.fields):
            raise serializers.ValidationError({"non_field_errors": "Campos desconhecidos."})
        return super().to_internal_value(data)


class JsonIntegerField(serializers.IntegerField):
    def to_internal_value(self, data):
        if type(data) is not int:
            self.fail("invalid")
        return super().to_internal_value(data)


class JsonStringField(serializers.CharField):
    def to_internal_value(self, data):
        if not isinstance(data, str):
            self.fail("invalid")
        return super().to_internal_value(data)


class NovaSessaoSerializer(StrictSerializer):
    entrada = serializers.DictField()
    data = serializers.DateField(required=False)


class VersaoSerializer(StrictSerializer):
    versao = JsonIntegerField(min_value=1)


class ExecutarSerializer(VersaoSerializer):
    ferramenta = serializers.ChoiceField(
        choices=[ferramenta["name"] for ferramenta in listar_ferramentas()],
    )
    argumentos = serializers.DictField()


class MensagemSerializer(VersaoSerializer):
    mensagem = JsonStringField(max_length=4000, allow_blank=False)


class ConfirmacaoSerializer(VersaoSerializer):
    acao_id = JsonStringField(max_length=32, min_length=32)


class SessaoSerializer(serializers.Serializer):
    sessao_id = serializers.UUIDField()
    versao = serializers.IntegerField()
    data = serializers.DateField()
    refeicoes = serializers.ListField(child=serializers.CharField())
    energia_dia_kcal = serializers.FloatField()
    metodo_energia = serializers.CharField()
    avisos = serializers.ListField(child=serializers.CharField())
    avisos_metas = serializers.ListField(child=serializers.CharField())


class ErroExecucaoSerializer(serializers.Serializer):
    codigo = serializers.CharField()
    mensagem = serializers.CharField()


class EnvelopeExecucaoSerializer(serializers.Serializer):
    versao = serializers.CharField()
    ok = serializers.BooleanField()
    ferramenta = serializers.CharField(allow_null=True)
    dados = serializers.JSONField(allow_null=True)
    avisos = serializers.ListField(child=serializers.CharField())
    avisos_metas = serializers.ListField(child=serializers.CharField())
    erro = ErroExecucaoSerializer(allow_null=True)


class ExecucaoResultadoSerializer(serializers.Serializer):
    sessao_id = serializers.UUIDField()
    versao = serializers.IntegerField()
    resultado = EnvelopeExecucaoSerializer()


class RetornoFerramentaSerializer(serializers.Serializer):
    ferramenta = serializers.CharField()
    resultado = serializers.JSONField(allow_null=True)


class AcaoPendenteSerializer(serializers.Serializer):
    id = serializers.CharField()
    ferramenta = serializers.CharField()
    argumentos = serializers.DictField()


class ConversaSerializer(serializers.Serializer):
    texto = serializers.CharField()
    ferramentas = serializers.ListField(child=serializers.CharField())
    limite_atingido = serializers.BooleanField()
    avisos = serializers.ListField(child=serializers.CharField())
    avisos_metas = serializers.ListField(child=serializers.CharField())
    dados = RetornoFerramentaSerializer(many=True)
    acoes_pendentes = AcaoPendenteSerializer(many=True)


class ConversaResultadoSerializer(serializers.Serializer):
    sessao_id = serializers.UUIDField()
    versao = serializers.IntegerField()
    resultado = ConversaSerializer()


class SalvarPerfilSerializer(StrictSerializer):
    cadastro = serializers.DictField()
    nao_misturar = serializers.ListField(
        child=serializers.ListField(child=JsonStringField(), min_length=2, max_length=2),
        required=False,
        default=list,
    )
    metodo = serializers.ChoiceField(choices=["anjos", "eer2023"], required=False, default="anjos")
    versao = JsonIntegerField(min_value=0, required=False)


class PerfilEnvelopeSerializer(serializers.Serializer):
    existe = serializers.BooleanField()
    perfil = serializers.JSONField(allow_null=True)


class GerarDiasSerializer(StrictSerializer):
    data_inicio = serializers.DateField()
    quantidade_dias = JsonIntegerField(min_value=1, max_value=14, required=False, default=7)
    politica = serializers.ChoiceField(
        choices=["bandit", "fixa", "aleatoria"], required=False, default="bandit",
    )


class IntervaloDiasQuerySerializer(StrictSerializer):
    inicio = serializers.DateField()
    fim = serializers.DateField()


class ListaDiasSerializer(serializers.Serializer):
    dias = serializers.ListField(child=serializers.JSONField())


class DiaEnvelopeSerializer(serializers.Serializer):
    dia = serializers.JSONField()


class EscolherDiaSerializer(VersaoSerializer):
    refeicao = serializers.ChoiceField(choices=["cafe_da_manha", "almoco", "lanche", "jantar"])
    posicao = JsonIntegerField(min_value=0, max_value=2)


class SubstitutosDiaSerializer(StrictSerializer):
    refeicao = serializers.ChoiceField(choices=["cafe_da_manha", "almoco", "lanche", "jantar"])
    posicao = JsonIntegerField(min_value=0, max_value=2)
    grupo = serializers.ChoiceField(
        choices=["proteina", "carboidrato", "leguminosa", "legumes", "fruta"],
    )
    n = JsonIntegerField(min_value=1, max_value=20, required=False, default=5)


class TrocarDiaSerializer(VersaoSerializer):
    refeicao = serializers.ChoiceField(choices=["cafe_da_manha", "almoco", "lanche", "jantar"])
    posicao = JsonIntegerField(min_value=0, max_value=2)
    grupo = serializers.ChoiceField(
        choices=["proteina", "carboidrato", "leguminosa", "legumes", "fruta"],
    )
    codigo_novo = JsonStringField(min_length=1, max_length=32)


class SubstitutosResultadoSerializer(serializers.Serializer):
    original = serializers.JSONField()
    gaveta_no_mapa = serializers.JSONField(allow_null=True)
    substitutos = serializers.ListField(child=serializers.JSONField())
    barrados_pela_trava = serializers.IntegerField()
