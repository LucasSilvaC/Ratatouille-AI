"""Contratos e núcleo determinístico inicial do Guardião.

Integrações com LLM, Nutripédia e Planejador são injetadas em etapas posteriores.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, model_validator


IDADE_MINIMA = 18
PAL_MINIMO = Decimal("1.40")
PAL_MAXIMO = Decimal("2.40")
PASSO_PAL = Decimal("0.01")


class StatusAtendimento(StrEnum):
    PERMITIDO = "PERMITIDO"
    COM_CUIDADOS = "COM_CUIDADOS"
    PENDENTE = "PENDENTE"
    NAO_PERMITIDO = "NAO_PERMITIDO"


class PoliticaAtendimento(StrEnum):
    ATENDE = "ATENDE"
    NAO_ATENDE = "NAO_ATENDE"


class ResultadoConsultaRAG(StrEnum):
    ENCONTRADA = "ENCONTRADA"
    NAO_ENCONTRADA = "NAO_ENCONTRADA"
    AMBIGUA = "AMBIGUA"
    INCOMPLETA = "INCOMPLETA"
    INDISPONIVEL = "INDISPONIVEL"


class Refeicao(StrEnum):
    CAFE_DA_MANHA = "cafe_da_manha"
    LANCHE_DA_MANHA = "lanche_da_manha"
    ALMOCO = "almoco"
    LANCHE_DA_TARDE = "lanche_da_tarde"
    JANTAR = "jantar"
    CEIA = "ceia"


class EstiloAlimentar(StrEnum):
    ONIVORA = "onivora"
    SEMIVEGETARIANA = "semivegetariana"
    OVOLACTOVEGETARIANA = "ovolactovegetariana"
    LACTOVEGETARIANA = "lactovegetariana"
    VEGANA = "vegana"
    PESCETARIANA = "pescetariana"
    MEDITERRANEA = "mediterranea"


class FaixaPAL(StrEnum):
    SEDENTARIO = "sedentario"
    POUCO_ATIVO = "pouco_ativo"
    ATIVO = "ativo"
    MUITO_ATIVO = "muito_ativo"


class TipoOrigemRestricao(StrEnum):
    DECLARACAO_USUARIO = "declaracao_usuario"
    REGRA_DETERMINISTICA = "regra_deterministica"
    DERIVADO_VERIFICADO = "derivado_verificado"
    POLITICA_PRODUTO = "politica_produto"


class TipoRelacaoIngrediente(StrEnum):
    DECLARADO_DIRETAMENTE = "declarado_diretamente"
    DERIVADO_VERIFICADO = "derivado_verificado"


class ModeloEstrito(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CadastroGuardiao(ModeloEstrito):
    """Cadastro validado estruturalmente, mantendo as declarações em texto."""

    nome: str | None = None
    pronome: str | None = None
    data_nascimento: date
    regiao: str = Field(min_length=1)
    altura_cm: Decimal = Field(ge=Decimal("50"), le=Decimal("250"))
    peso_kg: Decimal = Field(ge=Decimal("50"), le=Decimal("160"))
    sexo_biologico: str = Field(min_length=1)
    atividade_pal: Decimal = Field(
        ge=PAL_MINIMO,
        le=PAL_MAXIMO,
        multiple_of=PASSO_PAL,
    )
    estilo_alimentar: EstiloAlimentar
    alergias: list[str]
    intolerancias: list[str]
    condicoes_saude: list[str]
    refeicoes: list[Refeicao] = Field(min_length=3, max_length=6)
    nao_gosta: str = ""

    @model_validator(mode="after")
    def validar_cadastro(self, info: ValidationInfo) -> CadastroGuardiao:
        referencia = (info.context or {}).get("data_referencia", date.today())
        if not isinstance(referencia, date):
            raise ValueError("data_referencia precisa ser uma data")
        if self.data_nascimento > referencia:
            raise ValueError("data_nascimento não pode estar no futuro")
        if idade_em(self.data_nascimento, referencia) < IDADE_MINIMA:
            raise ValueError(f"idade mínima para atendimento: {IDADE_MINIMA} anos completos")
        if len(set(self.refeicoes)) != len(self.refeicoes):
            raise ValueError("refeicoes não pode conter valores repetidos")
        return self


class ReferenciaFonte(ModeloEstrito):
    documento: str = Field(min_length=1)
    pagina: int | None = Field(default=None, ge=1)
    trecho: str | None = None


class ProvenienciaRestricao(ModeloEstrito):
    tipo: TipoOrigemRestricao
    referencia: str = Field(min_length=1)
    versao: str | None = None


class RestricaoGuardiao(ModeloEstrito):
    identificador: str = Field(min_length=1)
    proveniencia: ProvenienciaRestricao


class IngredienteExcluido(ModeloEstrito):
    identificador: str = Field(min_length=1)
    relacao: TipoRelacaoIngrediente
    proveniencia: ProvenienciaRestricao

    @model_validator(mode="after")
    def validar_proveniencia(self) -> IngredienteExcluido:
        origem_esperada = {
            TipoRelacaoIngrediente.DECLARADO_DIRETAMENTE: TipoOrigemRestricao.DECLARACAO_USUARIO,
            TipoRelacaoIngrediente.DERIVADO_VERIFICADO: TipoOrigemRestricao.DERIVADO_VERIFICADO,
        }[self.relacao]
        if self.proveniencia.tipo != origem_esperada:
            raise ValueError("a proveniência deve corresponder à relação do ingrediente")
        return self


class OrientacaoSeguranca(ModeloEstrito):
    texto: str = Field(min_length=1)
    fontes: list[ReferenciaFonte] = Field(default_factory=list)


class AlertaGuardiao(ModeloEstrito):
    descricao: str = Field(min_length=1)
    fontes: list[ReferenciaFonte] = Field(default_factory=list)


class PendenciaGuardiao(ModeloEstrito):
    campo: str = Field(min_length=1)
    pergunta: str = Field(min_length=1)
    rodada: int = Field(ge=1, le=3)
    resposta: str | None = None


class JustificativaGuardiao(ModeloEstrito):
    resumo: str = Field(min_length=1)
    fontes: list[ReferenciaFonte] = Field(default_factory=list)


class ResultadoGuardiao(ModeloEstrito):
    perfil_validado: CadastroGuardiao
    restricoes: list[RestricaoGuardiao] = Field(default_factory=list)
    ingredientes_excluidos: list[IngredienteExcluido] = Field(default_factory=list)
    orientacoes_seguranca: list[OrientacaoSeguranca] = Field(default_factory=list)
    alertas: list[AlertaGuardiao] = Field(default_factory=list)
    pendencias: list[PendenciaGuardiao] = Field(default_factory=list)
    status_atendimento: StatusAtendimento
    justificativa: JustificativaGuardiao


class RespostaFichaRAG(ModeloEstrito):
    resultado_consulta: ResultadoConsultaRAG
    categoria: str | None = None
    ficha_id: str | None = None
    politica_atendimento: PoliticaAtendimento | None = None
    justificativa_politica: str | None = None
    referencia_politica: str | None = None
    versao_ficha: str | None = None
    revisada_em: date | None = None
    fontes: list[ReferenciaFonte] = Field(default_factory=list)

    @model_validator(mode="after")
    def validar_correspondencia(self) -> RespostaFichaRAG:
        if self.resultado_consulta == ResultadoConsultaRAG.ENCONTRADA and not self.ficha_id:
            raise ValueError("uma ficha encontrada precisa ter ficha_id")
        if self.politica_atendimento is not None:
            if (
                self.resultado_consulta != ResultadoConsultaRAG.ENCONTRADA
                or not self.ficha_id
                or not self.categoria
                or not self.justificativa_politica
                or not self.referencia_politica
                or not self.versao_ficha
            ):
                raise ValueError("política exige ficha inequívoca, justificativa e proveniência")
        return self


def idade_em(data_nascimento: date, referencia: date) -> int:
    """Calcula idade em anos completos na data de referência."""
    fez_aniversario = (referencia.month, referencia.day) >= (
        data_nascimento.month,
        data_nascimento.day,
    )
    return referencia.year - data_nascimento.year - (not fez_aniversario)


def faixa_pal(valor: Decimal) -> FaixaPAL:
    """Retorna o rótulo exibido para um PAL contínuo já validado."""
    if Decimal("1.40") <= valor <= Decimal("1.54"):
        return FaixaPAL.SEDENTARIO
    if Decimal("1.55") <= valor <= Decimal("1.69"):
        return FaixaPAL.POUCO_ATIVO
    if Decimal("1.70") <= valor <= Decimal("1.99"):
        return FaixaPAL.ATIVO
    if Decimal("2.00") <= valor <= Decimal("2.40"):
        return FaixaPAL.MUITO_ATIVO
    raise ValueError("PAL deve estar entre 1,40 e 2,40 em passos de 0,01")


def consolidar_status(
    *,
    bloqueio_deterministico: bool = False,
    resposta_rag: RespostaFichaRAG | None = None,
    consulta_rag_necessaria: bool = False,
    risco_novo_nao_resolvido: bool = False,
    pendencias_abertas: bool = False,
    requer_cuidados: bool = False,
) -> StatusAtendimento:
    """Consolida sinais; nenhuma saída livre da LLM pode definir bloqueio definitivo."""
    if bloqueio_deterministico:
        return StatusAtendimento.NAO_PERMITIDO

    if (
        resposta_rag is not None
        and resposta_rag.resultado_consulta == ResultadoConsultaRAG.ENCONTRADA
        and resposta_rag.politica_atendimento == PoliticaAtendimento.NAO_ATENDE
    ):
        return StatusAtendimento.NAO_PERMITIDO

    if risco_novo_nao_resolvido or pendencias_abertas:
        return StatusAtendimento.PENDENTE

    if consulta_rag_necessaria and (
        resposta_rag is None
        or resposta_rag.resultado_consulta != ResultadoConsultaRAG.ENCONTRADA
        or resposta_rag.politica_atendimento is None
    ):
        return StatusAtendimento.PENDENTE

    if requer_cuidados:
        return StatusAtendimento.COM_CUIDADOS

    return StatusAtendimento.PERMITIDO


def validar_cadastro(
    dados: dict[str, Any],
    *,
    data_referencia: date | None = None,
) -> CadastroGuardiao:
    """Valida o cadastro com uma data injetável para testes e processamento reproduzível."""
    contexto = {"data_referencia": data_referencia} if data_referencia is not None else None
    return CadastroGuardiao.model_validate(dados, context=contexto)


__all__ = [
    "AlertaGuardiao",
    "CadastroGuardiao",
    "EstiloAlimentar",
    "FaixaPAL",
    "IngredienteExcluido",
    "JustificativaGuardiao",
    "OrientacaoSeguranca",
    "PendenciaGuardiao",
    "PoliticaAtendimento",
    "ProvenienciaRestricao",
    "ReferenciaFonte",
    "RespostaFichaRAG",
    "ResultadoConsultaRAG",
    "ResultadoGuardiao",
    "Refeicao",
    "RestricaoGuardiao",
    "StatusAtendimento",
    "TipoOrigemRestricao",
    "TipoRelacaoIngrediente",
    "consolidar_status",
    "faixa_pal",
    "idade_em",
    "validar_cadastro",
]
