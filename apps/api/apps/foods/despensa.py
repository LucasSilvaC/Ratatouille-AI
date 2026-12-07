"""Leitura em lote do catálogo no formato de entrada do planejador."""

from ..models import AlimentoNutriente, DespensaPlanejador


ALERGENOS = (
    "alergeno_gluten", "alergeno_leite", "alergeno_ovos", "alergeno_peixes",
    "alergeno_crustaceos", "alergeno_amendoim", "alergeno_soja", "alergeno_castanhas_nozes",
)

NUTRIENTES = {
    ("Energia", "kcal"): "energia_kcal",
    ("Proteína", "g"): "proteina_g",
    ("Carboidrato total", "g"): "carboidrato_total_g",
    ("Lipídios", "g"): "lipidios_g",
    ("Fibra alimentar", "g"): "fibra_g",
    ("Sódio", "mg"): "sodio_mg",
}
MICRONUTRIENTES = {("Ferro", "mg"): "ferro_mg", ("Vitamina B12", "mcg"): "vit_b12_mcg"}


def carregar_despensa():
    """Retorna as linhas que o consumidor pode carregar num DataFrame e manter em memória."""
    marcacoes_validas = {f"alimento__marcacoes__{alergeno}__in": (0, 1) for alergeno in ALERGENOS}
    entradas = list(
        DespensaPlanejador.objects.filter(**marcacoes_validas)
        .select_related("alimento__alimento")
        .order_by("pk")
    )
    if not entradas:
        raise ValueError("Nenhum alimento elegível na despensa. Verifique a importação e as marcações de alérgenos.")

    por_codigo = {entrada.alimento_id: {} for entrada in entradas}
    colunas_nutrientes = NUTRIENTES | MICRONUTRIENTES
    medicoes = AlimentoNutriente.objects.filter(
        alimento_id__in=por_codigo,
        nutriente__componente__in=[componente for componente, _ in colunas_nutrientes],
        valor_numerico__isnull=False,
    ).values_list("alimento_id", "nutriente__componente", "nutriente__unidade", "valor_numerico")
    for codigo, componente, unidade, valor in medicoes.iterator():
        coluna = colunas_nutrientes.get((componente, unidade))
        if coluna is None:
            continue
        dados = por_codigo[codigo]
        if coluna in dados:
            raise ValueError(f"Medições duplicadas de {coluna} para {codigo}.")
        dados[coluna] = valor
    for codigo, dados in por_codigo.items():
        if not set(NUTRIENTES.values()).issubset(dados):
            raise ValueError(f"Medições nutricionais incompletas para {codigo}.")
        for coluna in MICRONUTRIENTES.values():
            dados.setdefault(coluna, 0.0)

    return [
        {
            "codigo": entrada.alimento_id,
            "descricao": entrada.alimento.alimento.descricao,
            "regiao": entrada.regiao,
            "refeicao": entrada.refeicao,
            "grupo": entrada.grupo,
            "camada": entrada.camada,
            "vezes": entrada.vezes,
            "porcao_g": entrada.porcao_g,
            "rank": entrada.rank,
            "grupo_tbca": entrada.alimento.grupo_tbca,
            "nova": entrada.alimento.nova,
            "nutriscore": entrada.alimento.nutriscore,
            "id_base": entrada.alimento.id_base,
            **entrada.alimento.marcacoes,
            **por_codigo[entrada.alimento_id],
        }
        for entrada in entradas
    ]
