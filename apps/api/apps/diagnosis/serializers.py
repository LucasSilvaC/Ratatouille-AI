"""Adapta contratos HTTP ao domínio do questionário."""

from rest_framework import serializers
from drf_spectacular.utils import extend_schema_field

from ..models import Pergunta, Resposta
from .domain import CONTRACT_FIELDS, InvalidAnswer, TypedAnswer, ensure_contract_editable


@extend_schema_field({"oneOf": [
    {"type": "string"}, {"type": "number"}, {"type": "boolean"},
    {"type": "array", "items": {"type": "string"}, "uniqueItems": True},
]})
class TypedValueField(serializers.Field):
    def to_internal_value(self, data):
        return data

    def to_representation(self, value):
        return value


class StrictModelSerializer(serializers.ModelSerializer):
    def to_internal_value(self, data):
        if isinstance(data, dict) and set(data) - set(self.fields):
            raise serializers.ValidationError({"non_field_errors": "Campos desconhecidos."})
        return super().to_internal_value(data)


class PerguntaSerializer(StrictModelSerializer):
    opcoes = serializers.ListField(max_length=100, required=False)

    class Meta:
        model = Pergunta
        fields = ("id", "pergunta", "opcoes", "aceita_texto_livre", "codigo", "tipo",
                  "grupo", "ordem", "obrigatoria", "unidade", "texto_maximo", "texto_minimo",
                  "numero_minimo", "numero_maximo", "casas_decimais",
                  "escolhas_minimas", "escolhas_maximas", "valor_padrao")

    def to_representation(self, instance):
        result = super().to_representation(instance)
        result["tipo"] = instance.tipo or ("texto" if instance.aceita_texto_livre else "escolha_unica")
        return result

    def validate(self, attrs):
        question = Pergunta()
        if self.instance:
            for field in self.Meta.fields:
                setattr(question, field, getattr(self.instance, field))
        for name, value in attrs.items():
            setattr(question, name, value)
        if not question.tipo:
            question.tipo = "texto" if question.aceita_texto_livre else "escolha_unica"
            attrs["tipo"] = question.tipo
        if "tipo" in attrs and "aceita_texto_livre" not in attrs:
            question.aceita_texto_livre = question.tipo == "texto"
            attrs["aceita_texto_livre"] = question.aceita_texto_livre
        try:
            contract = question.contract()
            if question.valor_padrao is not None:
                TypedAnswer(contract, question.valor_padrao)
            if self.instance:
                previous = {field: getattr(self.instance, field) for field in CONTRACT_FIELDS}
                previous["tipo"] = self.instance.tipo or (
                    "texto" if self.instance.aceita_texto_livre else "escolha_unica")
                ensure_contract_editable(
                    previous,
                    {field: getattr(question, field) for field in CONTRACT_FIELDS},
                    answered=self.instance.resposta_set.exists(),
                )
        except InvalidAnswer as error:
            raise serializers.ValidationError({"opcoes": str(error)}) from None
        return attrs


class RespostaSerializer(StrictModelSerializer):
    resposta = TypedValueField(write_only=True)

    class Meta:
        model = Resposta
        fields = ("id", "resposta", "usuario", "pergunta", "criada_em")
        read_only_fields = ("usuario", "criada_em")

    def validate(self, attrs):
        question = attrs.get("pergunta", getattr(self.instance, "pergunta", None))
        if "resposta" not in attrs:
            if "pergunta" in attrs and question.pk != self.instance.pergunta_id:
                raise serializers.ValidationError({"resposta": "Envie uma resposta para a nova pergunta."})
            return attrs
        question = Pergunta.objects.select_for_update().get(pk=question.pk)
        attrs["pergunta"] = question
        try:
            attrs["resposta"] = TypedAnswer(question.contract(), attrs["resposta"])
        except InvalidAnswer as error:
            raise serializers.ValidationError({"resposta": str(error)}) from None
        return attrs


class CadastroResultSerializer(serializers.Serializer):
    respostas = RespostaSerializer(many=True, read_only=True)
