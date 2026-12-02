"""Catálogo de coleta: IDs e rótulos dos protótipos, sem política clínica."""

from uuid import NAMESPACE_URL, uuid5
from .registration import REQUIRED_FIELDS


def question_code(field):
    return f"cadastro.{field}.v1"


def default_questions():
    definitions = (
        ("nome", "Como você se chama?", "texto", {"texto_minimo": 0, "texto_maximo": 60}),
        ("pronome", "Qual é o seu pronome?", "escolha_unica", {"opcoes": (
            ("", "Prefiro não informar"), ("ela/dela", "ela/dela"),
            ("ele/dele", "ele/dele"), ("elu/delu", "elu/delu"))}),
        ("data_nascimento", "Qual é a sua data de nascimento?", "data", {}),
        ("regiao", "Qual é a sua região?", "escolha_unica", {"opcoes": tuple(
            (value, value) for value in ("Brasil", "Norte", "Nordeste", "Centro-Oeste", "Sudeste", "Sul")),
            "valor_padrao": "Brasil"}),
        ("altura", "Qual é a sua altura?", "numero", {"unidade": "m", "numero_minimo": 1,
            "numero_maximo": 2.5, "casas_decimais": 2}),
        ("peso", "Qual é o seu peso?", "numero", {"unidade": "kg", "numero_minimo": 30,
            "numero_maximo": 300, "casas_decimais": 1}),
        ("sexo", "Qual é o seu sexo biológico?", "escolha_unica", {
            "opcoes": (("F", "Feminino"), ("M", "Masculino"))}),
        ("gestante", "Você está gestante?", "booleano", {"valor_padrao": False}),
        ("amamentando", "Você está amamentando?", "booleano", {"valor_padrao": False}),
        ("pal", "Qual é o seu nível de atividade física (PAL)?", "numero", {
            "numero_minimo": 1.4, "numero_maximo": 2.4, "casas_decimais": 2, "valor_padrao": 1.55}),
        ("estilo_alimentar", "Qual é o seu estilo alimentar?", "escolha_unica", {"opcoes": ESTILOS}),
        ("alergias", "Quais são as suas alergias?", "escolha_multipla", {"opcoes": ALERGIAS}),
        ("alergia_outra", "Outra alergia", "texto", {"texto_minimo": 0, "texto_maximo": 120}),
        ("intolerancias", "Quais são as suas intolerâncias?", "escolha_multipla", {"opcoes": INTOLERANCIAS}),
        ("intolerancia_outra", "Outra intolerância", "texto", {"texto_minimo": 0, "texto_maximo": 120}),
        ("condicoes_saude", "Quais são as suas condições de saúde?", "escolha_multipla", {"opcoes": CONDICOES}),
        ("refeicoes", "Quais refeições você faz?", "escolha_multipla", {"opcoes": REFEICOES,
            "escolhas_minimas": 1, "valor_padrao": ["cafe", "almoco", "jantar"]}),
        ("nao_gosta", "Quais alimentos você não gosta?", "texto", {"texto_minimo": 0, "texto_maximo": 300}),
    )
    for order, (field, label, kind, metadata) in enumerate(definitions, 1):
        code = question_code(field)
        values = {"id": str(uuid5(NAMESPACE_URL, f"ratatouille.ai/{code}")),
                  "codigo": code, "pergunta": label, "tipo": kind, "grupo": "cadastro",
                  "ordem": order, "obrigatoria": field in REQUIRED_FIELDS,
                  "aceita_texto_livre": kind == "texto", **metadata}
        if "opcoes" in values:
            values["opcoes"] = [{"valor": value, "rotulo": title} for value, title in values["opcoes"]]
        yield values

ESTILOS = (('onivora', 'Onívora'),
 ('semivegetariana', 'Semivegetariana'),
 ('ovolactovegetariana', 'Ovolactovegetariana'),
 ('lactovegetariana', 'Lactovegetariana'),
 ('vegana', 'Vegana'),
 ('pescetariana', 'Pescetariana'),
 ('mediterranea', 'Mediterrânea'))

ALERGIAS = (('ovo', 'Ovo'),
 ('leite', 'Leite (APLV)'),
 ('amendoim', 'Amendoim'),
 ('soja', 'Soja'),
 ('peixe', 'Peixes'),
 ('crustaceos', 'Crustáceos'),
 ('gergelim', 'Gergelim (sésamo)'),
 ('trigo', 'Trigo'),
 ('centeio', 'Centeio'),
 ('cevada', 'Cevada'),
 ('aveia', 'Aveia'),
 ('amendoa', 'Amêndoa'),
 ('avela', 'Avelã'),
 ('caju', 'Castanha-de-caju'),
 ('castanha_para', 'Castanha-do-Brasil'),
 ('macadamia', 'Macadâmia'),
 ('noz', 'Noz'),
 ('peca', 'Pecã'),
 ('pistache', 'Pistache'),
 ('pinoli', 'Pinoli'))

INTOLERANCIAS = (('lactose', 'Lactose'),
 ('gluten', 'Glúten'),
 ('frutose', 'Frutose'),
 ('sacarose', 'Sacarose'),
 ('frutos_do_mar', 'Frutos do mar'),
 ('corantes', 'Corantes alimentícios'),
 ('porco', 'Carne de porco'))

CONDICOES = (('celiaca', 'Doença celíaca'),
 ('dm2', 'Diabetes tipo 2 / pré-diabetes'),
 ('dm1', 'Diabetes tipo 1'),
 ('dm_gest', 'Diabetes gestacional'),
 ('has', 'Hipertensão'),
 ('dislip', 'Dislipidemia'),
 ('drc', 'Doença renal crônica'),
 ('litiase', 'Cálculo renal'),
 ('drge', 'Refluxo (DRGE)'),
 ('sii', 'Intestino irritável (SII)'),
 ('crohn', 'Doença de Crohn'),
 ('rcu', 'Retocolite ulcerativa'),
 ('diverticulose', 'Diverticulose sem crise'),
 ('diverticulite', 'Diverticulite aguda'),
 ('pancreatite', 'Pancreatite'),
 ('esteatose', 'Esteatose hepática'),
 ('cirrose', 'Cirrose'),
 ('anemia', 'Anemia ferropriva'),
 ('pku', 'Fenilcetonúria'),
 ('fc', 'Fibrose cística'),
 ('ta', 'Transtorno alimentar'),
 ('disfagia', 'Disfagia'),
 ('bariatrica', 'Pós-bariátrica'),
 ('ic', 'Insuficiência cardíaca'),
 ('gota', 'Gota / ácido úrico alto'))

REFEICOES = (('cafe', 'Café da manhã'),
 ('lanche_manha', 'Lanche da manhã'),
 ('almoco', 'Almoço'),
 ('lanche_tarde', 'Lanche da tarde'),
 ('jantar', 'Jantar'),
 ('ceia', 'Ceia'))
