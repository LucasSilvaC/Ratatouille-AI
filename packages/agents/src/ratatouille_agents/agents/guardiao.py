"""Contratos e núcleo determinístico inicial do Guardião.

Sugestões de LLM e dados do Planejador não alteram as decisões deste núcleo.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import Any

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationInfo,
    computed_field,
    model_validator,
)


IDADE_MINIMA = 18
IMC_LIMITE_PESO_NORMAL = Decimal("18.5")
IMC_LIMITE_SOBREPESO = Decimal("25")
IMC_LIMITE_OBESIDADE_I = Decimal("30")
IMC_LIMITE_OBESIDADE_II = Decimal("35")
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
    VEGETARIANA = "vegetariana"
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


class FaixaIMC(StrEnum):
    ABAIXO_DO_PESO_NORMAL = "ABAIXO_DO_PESO_NORMAL"
    PESO_NORMAL = "PESO_NORMAL"
    SOBREPESO = "SOBREPESO"
    OBESIDADE_GRAU_I = "OBESIDADE_GRAU_I"
    OBESIDADE_GRAU_II_OU_MAIS = "OBESIDADE_GRAU_II_OU_MAIS"


class TipoOrigemRestricao(StrEnum):
    DECLARACAO_USUARIO = "declaracao_usuario"
    REGRA_DETERMINISTICA = "regra_deterministica"
    DERIVADO_VERIFICADO = "derivado_verificado"
    POLITICA_PRODUTO = "politica_produto"


class TipoRelacaoIngrediente(StrEnum):
    DECLARADO_DIRETAMENTE = "declarado_diretamente"
    DERIVADO_VERIFICADO = "derivado_verificado"


class TipoPendenciaGuardiao(StrEnum):
    ESCLARECIMENTO_USUARIO = "ESCLARECIMENTO_USUARIO"
    ANALISE_SEGURANCA = "ANALISE_SEGURANCA"
    CONSULTA_RAG = "CONSULTA_RAG"
    AVALIACAO_EXTERNA = "AVALIACAO_EXTERNA"


class ClassificacaoPoliticaSugerida(StrEnum):
    ATENDE = "ATENDE"
    NAO_ATENDE = "NAO_ATENDE"
    INCONCLUSIVO = "INCONCLUSIVO"


class FundamentacaoSugestaoPolitica(StrEnum):
    EXPLICITA = "EXPLICITA"
    INFERIDA = "INFERIDA"
    INCONCLUSIVA = "INCONCLUSIVA"


class EstadoExtracaoSugestao(StrEnum):
    NAO_SOLICITADA = "NAO_SOLICITADA"
    CONCLUIDA = "CONCLUIDA"
    INDISPONIVEL = "INDISPONIVEL"


class EstadoSugestaoPolitica(StrEnum):
    PENDENTE_AVALIACAO = "PENDENTE_AVALIACAO"


class CategoriaConsultaNutripedia(StrEnum):
    ALERGIA = "alergia"
    INTOLERANCIA = "intolerância"
    CONDICAO_SAUDE = "condição de saúde"
    ESTILO_ALIMENTAR = "estilo alimentar"


class EstadoPendenciaGuardiao(StrEnum):
    ABERTA = "ABERTA"
    RESOLVIDA = "RESOLVIDA"


class ModeloEstrito(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CadastroGuardiao(ModeloEstrito):
    """Cadastro validado estruturalmente, mantendo as declarações em texto."""

    nome: str | None = None
    pronome: str | None = None
    data_nascimento: date
    regiao: str = Field(min_length=1)
    altura_cm: Decimal = Field(ge=Decimal("100"), le=Decimal("250"))
    peso_kg: Decimal = Field(ge=Decimal("30"), le=Decimal("250"))
    sexo_biologico: str = Field(min_length=1)
    atividade_pal: Decimal = Field(
        ge=PAL_MINIMO,
        le=PAL_MAXIMO,
        multiple_of=PASSO_PAL,
    )
    gestante: bool = False
    lactante: bool = False
    amamentando: bool = False
    estilo_alimentar: EstiloAlimentar
    alergias: list[str]
    intolerancias: list[str]
    condicoes_saude: list[str]
    refeicoes: list[Refeicao] = Field(min_length=3, max_length=6)
    nao_gosta: str = ""

    def _calcular_imc_preciso(self) -> Decimal:
        altura_m = self.altura_cm / Decimal("100")
        return self.peso_kg / (altura_m * altura_m)

    @computed_field
    @property
    def imc(self) -> Decimal:
        return self._calcular_imc_preciso().quantize(Decimal("0.01"))

    @computed_field
    @property
    def faixa_imc(self) -> FaixaIMC:
        imc = self._calcular_imc_preciso()
        if imc < IMC_LIMITE_PESO_NORMAL:
            return FaixaIMC.ABAIXO_DO_PESO_NORMAL
        if imc < IMC_LIMITE_SOBREPESO:
            return FaixaIMC.PESO_NORMAL
        if imc < IMC_LIMITE_OBESIDADE_I:
            return FaixaIMC.SOBREPESO
        if imc < IMC_LIMITE_OBESIDADE_II:
            return FaixaIMC.OBESIDADE_GRAU_I
        return FaixaIMC.OBESIDADE_GRAU_II_OU_MAIS

    @property
    def imc_atendido(self) -> bool:
        return self.faixa_imc in {
            FaixaIMC.PESO_NORMAL,
            FaixaIMC.SOBREPESO,
            FaixaIMC.OBESIDADE_GRAU_I,
        }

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


class RegraSugeridaGuardiao(ModeloEstrito):
    descricao: str = Field(min_length=1)
    fontes: list[ReferenciaFonte] = Field(min_length=1)
    restricoes_planejador: list[str] = Field(default_factory=list)


class RegraOperacionalGuardiao(ModeloEstrito):
    """Rule supported by cited sources and limited to the planner vocabulary."""

    categoria: CategoriaConsultaNutripedia
    declaracao: str = Field(min_length=1)
    restricoes_planejador: list[str] = Field(min_length=1)
    fontes: list[ReferenciaFonte] = Field(min_length=1)


class SugestaoPoliticaGuardiao(ModeloEstrito):
    estado: EstadoSugestaoPolitica = EstadoSugestaoPolitica.PENDENTE_AVALIACAO
    politica_sugerida: ClassificacaoPoliticaSugerida
    fundamentacao: FundamentacaoSugestaoPolitica
    justificativa: str = Field(min_length=1)
    regras_sugeridas: list[RegraSugeridaGuardiao] = Field(default_factory=list)
    fontes: list[ReferenciaFonte] = Field(min_length=1)
    modelo: str = Field(min_length=1)

    @model_validator(mode="after")
    def validar_fundamentacao(self) -> SugestaoPoliticaGuardiao:
        inconclusiva = (
            self.politica_sugerida == ClassificacaoPoliticaSugerida.INCONCLUSIVO
        )
        fundamentacao_inconclusiva = (
            self.fundamentacao == FundamentacaoSugestaoPolitica.INCONCLUSIVA
        )
        if inconclusiva != fundamentacao_inconclusiva:
            raise ValueError(
                "política e fundamentação devem concordar quando a sugestão for inconclusiva"
            )
        return self


class RespostaNutripediaGuardiao(ModeloEstrito):
    categoria: CategoriaConsultaNutripedia
    declaracao: str = Field(min_length=1)
    texto: str = Field(min_length=1)
    modelo: str = Field(min_length=1)
    recusou: bool
    citou_fonte: bool
    fontes: list[ReferenciaFonte] = Field(default_factory=list)
    sugestao_politica: SugestaoPoliticaGuardiao | None = None
    estado_extracao_sugestao: EstadoExtracaoSugestao = (
        EstadoExtracaoSugestao.NAO_SOLICITADA
    )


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
    tipo: TipoPendenciaGuardiao
    estado: EstadoPendenciaGuardiao = EstadoPendenciaGuardiao.ABERTA
    descricao: str = Field(min_length=1)
    campo: str | None = Field(default=None, min_length=1)
    pergunta: str | None = Field(default=None, min_length=1)
    rodada: int | None = Field(default=None, ge=1, le=3)
    resposta: str | None = Field(default=None, min_length=1)

    @model_validator(mode="after")
    def validar_dados_interativos(self) -> PendenciaGuardiao:
        if self.tipo == TipoPendenciaGuardiao.ESCLARECIMENTO_USUARIO:
            if not self.campo or not self.pergunta or self.rodada is None:
                raise ValueError(
                    "esclarecimento ao usuário exige campo, pergunta e rodada"
                )
            if self.estado == EstadoPendenciaGuardiao.RESOLVIDA and not self.resposta:
                raise ValueError("esclarecimento resolvido exige uma resposta registrada")
        elif self.pergunta is not None or self.rodada is not None or self.resposta is not None:
            raise ValueError(
                "pergunta, rodada e resposta só se aplicam a esclarecimentos ao usuário"
            )
        return self


class JustificativaGuardiao(ModeloEstrito):
    resumo: str = Field(min_length=1)
    fontes: list[ReferenciaFonte] = Field(default_factory=list)


class ResultadoGuardiao(ModeloEstrito):
    perfil_validado: CadastroGuardiao
    restricoes: list[RestricaoGuardiao] = Field(default_factory=list)
    ingredientes_excluidos: list[IngredienteExcluido] = Field(default_factory=list)
    regras_operacionais: list[RegraOperacionalGuardiao] = Field(default_factory=list)
    respostas_nutripedia: list[RespostaNutripediaGuardiao] = Field(default_factory=list)
    orientacoes_seguranca: list[OrientacaoSeguranca] = Field(default_factory=list)
    alertas: list[AlertaGuardiao] = Field(default_factory=list)
    pendencias: list[PendenciaGuardiao] = Field(default_factory=list)
    status_atendimento: StatusAtendimento
    justificativa: JustificativaGuardiao

    @model_validator(mode="after")
    def validar_coerencia_status(self) -> ResultadoGuardiao:
        tem_pendencias_abertas = any(
            pendencia.estado == EstadoPendenciaGuardiao.ABERTA
            for pendencia in self.pendencias
        )
        status_pendente = self.status_atendimento == StatusAtendimento.PENDENTE
        if status_pendente and not tem_pendencias_abertas:
            raise ValueError("status PENDENTE exige pelo menos um impedimento em aberto")
        if not status_pendente and tem_pendencias_abertas:
            raise ValueError(
                "status diferente de PENDENTE não pode ter impedimentos em aberto"
            )
        return self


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
    "CategoriaConsultaNutripedia",
    "ClassificacaoPoliticaSugerida",
    "EstiloAlimentar",
    "EstadoPendenciaGuardiao",
    "EstadoExtracaoSugestao",
    "EstadoSugestaoPolitica",
    "FaixaIMC",
    "FaixaPAL",
    "FundamentacaoSugestaoPolitica",
    "IngredienteExcluido",
    "JustificativaGuardiao",
    "OrientacaoSeguranca",
    "PendenciaGuardiao",
    "PoliticaAtendimento",
    "ProvenienciaRestricao",
    "ReferenciaFonte",
    "RegraSugeridaGuardiao",
    "RegraOperacionalGuardiao",
    "RespostaNutripediaGuardiao",
    "RespostaFichaRAG",
    "ResultadoConsultaRAG",
    "ResultadoGuardiao",
    "Refeicao",
    "RestricaoGuardiao",
    "StatusAtendimento",
    "SugestaoPoliticaGuardiao",
    "TipoOrigemRestricao",
    "TipoPendenciaGuardiao",
    "TipoRelacaoIngrediente",
    "consolidar_status",
    "faixa_pal",
    "idade_em",
    "validar_cadastro",
]
