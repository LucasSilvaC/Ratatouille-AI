"""Bancada de testes do RatatouilleIA: o fluxo inteiro numa página.

    cadastro → Guardião (matriz + fichas, RAG opcional) → adaptador → Planejador (Montador + Avaliador + SOM)
             → conversa com a LLM do Montador

Esta página não decide nada: ela só chama a API de IA (apps/ai-api) e o servidor da LLM do Montador
(packages/montador-agent) e mostra o que cada etapa devolveu. Como subir tudo: demo/LEIA-ME.md.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from datetime import UTC, date, datetime

import streamlit as st

API = os.getenv("AI_API_URL", "http://127.0.0.1:8100").rstrip("/")
AGENTE = os.getenv("MONTADOR_AGENTE_URL", "http://127.0.0.1:8200").rstrip("/")

REFEICOES_3 = ["cafe_da_manha", "almoco", "jantar"]
REFEICOES_5 = ["cafe_da_manha", "lanche_da_manha", "almoco", "lanche_da_tarde", "jantar"]
NOME_REFEICAO = {"cafe_da_manha": "Café da manhã", "lanche_da_manha": "Lanche da manhã", "almoco": "Almoço",
                 "lanche_da_tarde": "Lanche da tarde", "jantar": "Jantar"}
GRUPO_DO_ROTULO = {"Proteína": "proteina", "Carboidrato": "carboidrato", "Leguminosa": "leguminosa",
                   "Legumes": "legumes", "Verduras": "verduras", "Fruta": "fruta"}
ESTILOS = ["onivora", "semivegetariana", "vegetariana", "ovolactovegetariana", "lactovegetariana", "vegana", "pescetariana",
           "mediterranea"]
REGIOES = ["Norte", "Nordeste", "Centro-Oeste", "Sudeste", "Sul"]
COR_STATUS = {"PERMITIDO": "green", "COM_CUIDADOS": "orange", "PENDENTE": "red", "NAO_PERMITIDO": "red"}


# ---------------------------------------------------------------- chamadas HTTP
def chamar(metodo: str, url: str, corpo: dict | None = None, espera: int = 180) -> tuple[int, object]:
    """Chama a API e devolve (status, json). Status 0 = não conectou."""
    dados = json.dumps(corpo).encode() if corpo is not None else None
    pedido = urllib.request.Request(url, data=dados, method=metodo,
                                    headers={"Content-Type": "application/json", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(pedido, timeout=espera) as resposta:
            return resposta.status, json.loads(resposta.read() or b"{}")
    except urllib.error.HTTPError as erro:
        try:
            return erro.code, json.loads(erro.read() or b"{}")
        except json.JSONDecodeError:
            return erro.code, {"detail": erro.reason}
    except (urllib.error.URLError, TimeoutError, ConnectionError) as erro:
        return 0, {"detail": f"não conectou em {url}: {erro}"}


def tarefa(nome: str, corpo: dict | None = None) -> object | None:
    """POST /montador/sessoes/{id}/{nome}. Mostra o erro na tela e devolve None se falhar."""
    sid = st.session_state.sessao["sessao_id"]
    status, resposta = chamar("POST", f"{API}/montador/sessoes/{sid}/{nome}", corpo or {})
    if status != 200:
        mostrar_erro(status, resposta)
        return None
    return resposta


def mostrar_erro(status: int, resposta) -> None:
    detalhe = resposta.get("detail", resposta) if isinstance(resposta, dict) else resposta
    if status == 404:
        st.error("A sessão não existe mais na API (ela guarda as sessões em memória e foi reiniciada?). "
                 "Envie o cadastro de novo na aba 1.")
    elif isinstance(detalhe, str):
        st.error(f"Erro {status}: {detalhe}")
    else:
        st.error(f"Erro {status}")
        st.json(detalhe)


@st.cache_data(ttl=10, show_spinner=False)
def diagnostico() -> dict | None:
    status, d = chamar("GET", f"{API}/montador/diagnostico", espera=5)
    return d if status == 200 else None


@st.cache_data(ttl=10, show_spinner=False)
def agente_no_ar() -> bool:
    return chamar("GET", f"{AGENTE}/health", espera=5)[0] == 200


# ---------------------------------------------------------------- estado da página
def iniciar_estado() -> None:
    padrao = {"sessao": None, "cadastro": None, "bloqueio": None, "dia": None, "substitutos": {},
              "historico_llm": [], "conversa": [], "plano_desatualizado": False, "resumo_dia": None,
              "visao_usuario": True}
    for chave, valor in padrao.items():
        st.session_state.setdefault(chave, valor)


def nova_sessao(resposta: dict, cadastro: dict) -> None:
    st.session_state.update(sessao=resposta, cadastro=cadastro, bloqueio=None, dia=None, substitutos={},
                            historico_llm=[], conversa=[], plano_desatualizado=False)


def atualizar_preferencias(resposta: dict) -> None:
    """As respostas de /evitar, /ver-menos, /opcoes e /dia trazem as preferências em vigor."""
    if isinstance(resposta, dict) and "preferencias" in resposta and st.session_state.sessao:
        st.session_state.sessao["preferencias"] = resposta["preferencias"]


def pct(gramas: float, kcal_por_g: int, energia: float) -> str:
    return f"{100 * kcal_por_g * gramas / energia:.0f}%" if energia else "—"


# ---------------------------------------------------------------- barra lateral
def barra_lateral(diag: dict | None) -> None:
    with st.sidebar:
        st.header("Bancada de testes")
        st.caption("Esta página só chama a API de IA e a LLM do Montador e mostra o que cada etapa devolveu.")
        st.subheader("Serviços")
        if diag is None:
            st.error(f"API de IA fora do ar ({API}). Suba com o demo/subir_demo.sh.")
        else:
            st.success(f"API de IA no ar ({API})")
        if agente_no_ar():
            st.success(f"LLM do Montador no ar ({AGENTE})")
        else:
            st.warning(f"LLM do Montador fora do ar ({AGENTE}). Só a aba 4 depende dela.")
        if diag:
            st.subheader("Configuração da API")
            if diag["matriz_de_teste"]:
                st.warning("Matriz e fichas **de teste**: as aprovações e os blocos são falsos, só para ver o "
                           "fluxo funcionando. Não são revisão humana.")
            else:
                st.info("Matriz e fichas **reais**. Hoje nenhuma linha da matriz está aprovada, então todo "
                        "cadastro é bloqueado.")
            st.write(f"Matriz: `{diag['matriz_politicas']}`  \nFichas: `{diag['fichas']}`")
            st.write("RAG (Nutripédia): " + ("**ligado**" if diag["rag_ligado"] else "desligado"))
        st.divider()
        if st.session_state.sessao:
            s = st.session_state.sessao
            st.write(f"Sessão `{s['sessao_id'][:8]}…` · {s['data']} · {s['energia_dia_kcal']} kcal/dia")
            if s.get("estado_recuperado"):
                st.caption("O bandit retomou o que aprendeu desta pessoa (estado salvo em .mlops/).")
        if st.button("Recomeçar do zero", use_container_width=True):
            for chave in list(st.session_state.keys()):
                del st.session_state[chave]
            st.rerun()


# ---------------------------------------------------------------- 1. cadastro
def opcoes_da_matriz(diag: dict | None, categoria: str) -> tuple[list[str], dict[str, str]]:
    """As declarações da matriz numa categoria e o estado de cada uma (para mostrar no formulário)."""
    if not diag:
        return [], {}
    linhas = [d for d in diag["declaracoes"] if d["categoria"].lower().startswith(categoria)]
    return [d["declaracao"] for d in linhas], {d["declaracao"]: d["estado"] for d in linhas}


def aba_cadastro(diag: dict | None) -> None:
    st.markdown(
        "**O que acontece aqui.** Você preenche o cadastro como a pessoa preencheria no app. Ao enviar, a API "
        "roda `POST /montador/sessoes/cadastro`, que faz quatro coisas em sequência:\n"
        "1. **Guardião** (`analisar_cadastro`): valida o cadastro e decide o status. Uma alergia, intolerância "
        "ou condição só é liberada se a linha dela na matriz de políticas estiver **APROVADA** com política "
        "ATENDE; senão o status fica PENDENTE e nada é montado. Com o RAG ligado, ele também consulta a "
        "Nutripédia, mas só para anexar evidências: o RAG não libera nem bloqueia nada.\n"
        "2. **Adaptador** (`integracao_guardiao.py`): transforma o resultado em entrada do Planejador. As "
        "restrições vêm dos IDs aprovados na matriz; exclusões, critérios e faixas de macros vêm do bloco da "
        "ficha que a linha aprovada aponta (só fichas com `revisado_por`).\n"
        "3. **Planejador**: calcula as metas do dia (calculadora DRI) e prepara Montador, Avaliador e SOM.\n"
        "4. A sessão fica guardada na API; as outras abas usam ela.")
    alergias, est_al = opcoes_da_matriz(diag, "alergia")
    intolerancias, est_in = opcoes_da_matriz(diag, "intoler")
    condicoes, est_co = opcoes_da_matriz(diag, "condicao de saude")
    estados = {**est_al, **est_in, **est_co}

    def rotulo(item: str) -> str:
        estado = estados.get(item)
        return f"{item} · {estado.lower()}" if estado else f"{item} · fora da matriz"

    with st.form("form_cadastro"):
        st.caption("Ao lado de cada declaração aparece o estado dela na matriz que a API está lendo. Só "
                   "'aprovada' deixa o cadastro passar. Você pode digitar uma declaração que não está na lista.")
        c1, c2, c3 = st.columns(3)
        nascimento = c1.date_input("Data de nascimento", date(1990, 1, 1), min_value=date(1920, 1, 1),
                                   max_value=datetime.now(UTC).date(), format="DD/MM/YYYY")
        sexo = c2.selectbox("Sexo biológico", ["F", "M"])
        regiao = c3.selectbox("Região onde mora", REGIOES, index=3)
        origem = st.selectbox("Região de origem", ["(a mesma)", *REGIOES],
                              help="Com uma região de origem diferente, as opções cruzam os alimentos mais comidos "
                                   "nas duas regiões.")
        c1, c2, c3 = st.columns(3)
        altura = c1.number_input("Altura (cm)", 100, 250, 165)
        peso = c2.number_input("Peso (kg)", 30.0, 250.0, 62.0, step=0.5)
        pal = c3.slider("Nível de atividade (PAL)", 1.40, 2.40, 1.70, 0.01,
                        help="1,40 = muito sedentário; 2,40 = muito ativo. A calculadora DRI usa para a energia.")
        estilo = st.selectbox("Estilo alimentar", ESTILOS)
        sel_alergias = st.multiselect("Alergias", alergias, default=[a for a in ["Amendoim"] if a in alergias],
                                      format_func=rotulo, accept_new_options=True)
        sel_intol = st.multiselect("Intolerâncias", intolerancias, format_func=rotulo, accept_new_options=True)
        padrao_cond = [c for c in ["Diabetes tipo 2 / pré-diabetes", "Refluxo (DRGE)"] if c in condicoes]
        sel_cond = st.multiselect("Condições de saúde", condicoes, default=padrao_cond, format_func=rotulo,
                                  accept_new_options=True)
        c1, c2, c3 = st.columns(3)
        gestante = c1.checkbox("Gestante", help="Gestação e lactação bloqueiam o atendimento: pedem acompanhamento.")
        lactante = c2.checkbox("Lactante")
        amamentando = c3.checkbox("Amamentando")
        c1, c2 = st.columns(2)
        n_refeicoes = c1.radio("Refeições por dia", [5, 3], horizontal=True)
        nao_gosta = c2.text_input("Não gosta de (separe por vírgula)", "")
        c1, c2 = st.columns(2)
        data_plano = c1.date_input("Data do plano", datetime.now(UTC).date(), format="DD/MM/YYYY")
        chave_pessoa = c2.text_input("Chave da pessoa", "demo",
                                     help="Semente do sorteio: a mesma chave e a mesma data dão as mesmas opções.")
        enviar = st.form_submit_button("Enviar ao Guardião", type="primary")
    if not enviar:
        return
    cadastro = {"data_nascimento": nascimento.isoformat(), "regiao": regiao, "altura_cm": altura,
                "peso_kg": peso, "sexo_biologico": sexo, "atividade_pal": f"{pal:.2f}",
                "estilo_alimentar": estilo, "alergias": sel_alergias, "intolerancias": sel_intol,
                "condicoes_saude": sel_cond, "refeicoes": REFEICOES_5 if n_refeicoes == 5 else REFEICOES_3,
                "nao_gosta": nao_gosta, "gestante": gestante, "lactante": lactante, "amamentando": amamentando}
    enviar_cadastro(cadastro, data_plano.isoformat(), chave_pessoa,
                    regiao_origem=None if origem == "(a mesma)" else origem)


def enviar_cadastro(cadastro: dict, data: str, chave_pessoa: str, estado: dict | None = None,
                    regiao_origem: str | None = None) -> None:
    with st.spinner("Guardião analisando, adaptador montando a entrada, Planejador calculando as metas..."):
        status, resposta = chamar("POST", f"{API}/montador/sessoes/cadastro",
                                  {"cadastro": cadastro, "data": data, "chave_pessoa": chave_pessoa,
                                   "estado_bandit": estado, "regiao_origem": regiao_origem})
    if status == 200:
        st.session_state.resumo_dia = None
        nova_sessao(resposta, {**cadastro, "_data": data, "_chave": chave_pessoa, "_origem": regiao_origem})
        st.success("Sessão criada. Veja a decisão do Guardião na aba 2 e o plano na aba 3.")
    elif status == 422 and isinstance(resposta.get("detail"), dict):
        st.session_state.update(sessao=None, bloqueio=resposta["detail"], dia=None)
        st.warning("O Guardião não liberou o cadastro. Veja o porquê na aba 2.")
    else:
        st.session_state.update(sessao=None, bloqueio=None)
        mostrar_erro(status, resposta)


# ---------------------------------------------------------------- 2. Guardião
def mostrar_rag(respostas: list[dict]) -> None:
    st.subheader("Respostas da Nutripédia (RAG)")
    if not respostas:
        st.caption("Nenhuma: o RAG está desligado na API (veja a barra lateral) ou não houve declaração de "
                   "segurança. Ligar o RAG não muda o plano; só anexa estas evidências.")
        return
    for r in respostas:
        titulo = f"{r['categoria']}: {r['declaracao']}" + (" · recusou responder" if r["recusou"] else "")
        with st.expander(titulo):
            st.write(r["texto"])
            st.caption(f"modelo {r['modelo']} · citou fonte: {'sim' if r['citou_fonte'] else 'não'}")
            st.table([{"documento": f["documento"], "página": f.get("pagina")} for f in r["fontes"]])


def aba_guardiao() -> None:
    st.markdown(
        "**O que aparece aqui.** A decisão do Guardião e a entrada que o adaptador montou para o Planejador. "
        "Status possíveis: **PERMITIDO** (nada a observar), **COM_CUIDADOS** (tudo que foi declarado tem "
        "política aprovada; segue com avisos), **PENDENTE** (alguma declaração sem aprovação: nada é montado) "
        "e **NAO_PERMITIDO** (fora do escopo, ex.: IMC muito baixo).")
    bloqueio = st.session_state.bloqueio
    if bloqueio:
        status = bloqueio["status_atendimento"]
        st.markdown(f"### Status: :{COR_STATUS.get(status, 'gray')}[{status}]")
        st.write(bloqueio["justificativa"])
        st.subheader("Pendências (o que impede o plano)")
        for p in bloqueio["pendencias"]:
            st.write(f"- {p}")
        if bloqueio["alertas"]:
            st.subheader("Alertas")
            for a in bloqueio["alertas"]:
                st.write(f"- {a}")
        mostrar_rag(bloqueio.get("respostas_nutripedia", []))
        return
    s = st.session_state.sessao
    if not s:
        st.info("Envie um cadastro na aba 1.")
        return
    g = s["guardiao"]
    st.markdown(f"### Status: :{COR_STATUS.get(g['status_atendimento'], 'gray')}[{g['status_atendimento']}]")
    st.write(g["justificativa"])
    if g.get("alertas"):
        st.subheader("Alertas")
        for a in g["alertas"]:
            st.write(f"- {a}")
    mostrar_rag(g.get("respostas_nutripedia", []))
    st.subheader("Entrada que o adaptador montou para o Planejador")
    e = s["entrada_planejador"]
    st.table([
        {"campo": "dados_dri", "de onde veio": "cadastro (idade calculada pela data de nascimento)",
         "itens": 1},
        {"campo": "restricoes", "de onde veio": "IDs aprovados na matriz para cada declaração",
         "itens": len(e.get("restricoes", []))},
        {"campo": "ingredientes_excluidos", "de onde veio": "Guardião + excluir_alimentos das fichas aprovadas",
         "itens": len(e.get("ingredientes_excluidos", []))},
        {"campo": "criterios_excluidos", "de onde veio": "excluir_criterios das fichas aprovadas",
         "itens": len(e.get("criterios_excluidos", []))},
        {"campo": "faixas_macro", "de onde veio": "carboidrato_pct e gordura_pct das fichas revisadas",
         "itens": len(e.get("faixas_macro", []))},
        {"campo": "avisos", "de onde veio": "alertas e orientações do Guardião (vão junto com as opções)",
         "itens": len(e.get("avisos", []))},
    ])
    with st.expander("JSON completo da entrada"):
        st.json(e)


# ---------------------------------------------------------------- 3. plano do dia
def painel_metas_e_preferencias(s: dict) -> None:
    m = s["metas_macro"]
    c1, c2, c3 = st.columns(3)
    c1.metric("Energia do dia", f"{s['energia_dia_kcal']} kcal", help=f"método: {s['metodo_energia']}")
    c2.metric("Faixas de macros", "do Guardião" if m["origem"] == "guardiao" else "padrão")
    c3.metric("Restrições", len(s["restricoes"]))
    st.table([{"macronutriente": nome, "faixa (% da energia)": f"{f[0]:.0f}–{f[1]:.0f}%",
               "meta": f"{m['metas_pct'][nome]:.0f}%"} for nome, f in m["faixas_pct"].items()])
    for ficha in m["fichas"]:
        st.caption(f"Faixa da ficha `{ficha.get('fonte', '?')}` ({ficha.get('motivo', '')}), revisada por "
                   f"{ficha.get('revisado_por', '?')}.")
    p = s.get("preferencias", {})
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Evitados** (não aparecem em nada)")
        linhas = [{"termo": e["termo"], "origem": e["origem"], "motivo": e["motivo"], "fonte": e.get("fonte", "")}
                  for e in p.get("evitar", [])]
        linhas += [{"termo": f"sem {c['criterio']}", "origem": "guardiao (critério)", "motivo": c["motivo"],
                    "fonte": c.get("fonte", "")} for c in p.get("criterios_excluidos", [])]
        if linhas:
            st.table(linhas)
        else:
            st.caption("nada")
        if s["restricoes"]:
            st.caption("Restrições do perfil: " + ", ".join(s["restricoes"]))
    with c2:
        st.markdown("**Ver menos** (permitidos, mas com nota menor)")
        vm = p.get("ver_menos", [])
        if vm:
            st.table([{"termo": v["termo"], "nível": v["nivel"]} for v in vm])
        else:
            st.caption("nada")
    with st.form("form_pedidos", clear_on_submit=True):
        st.caption("Os mesmos pedidos que a LLM faz pelo chat, direto pela API: `/evitar` tira o alimento de "
                   "tudo; `/ver-menos` só baixa a nota (até 3 níveis). Depois, monte o dia de novo.")
        c1, c2, c3 = st.columns([3, 1, 1])
        termo = c1.text_input("Alimento", placeholder="ex.: limão")
        evitar = c2.form_submit_button("Evitar")
        menos = c3.form_submit_button("Ver menos")
    if (evitar or menos) and termo:
        r = tarefa("evitar" if evitar else "ver-menos", {"termo": termo})
        if r:
            atualizar_preferencias(r)
            st.session_state.dia = None
            st.rerun()


# ---------------------------------------------------------------- visão do usuário: desenho em vez de texto
# quadrante -> (rótulo, preenchimento, borda, texto); cores claras com texto escuro leem bem nos dois temas
QUADRANTES_SVG = {"legumes": ("legumes", "#FAEEDA", "#EF9F27", "#633806"),
                  "verduras": ("verduras", "#EAF3DE", "#97C459", "#27500A"),
                  "cereais": ("cereais", "#EFEFEF", "#B3B3B3", "#444444"),
                  "proteinas": ("proteínas", "#FAECE7", "#F0997B", "#712B13")}
ICONE_GRUPO = {"cereais": "🌾", "raízes e tubérculos": "🥔", "feijões e leguminosas": "🫘", "carnes e ovos": "🍗",
               "leites e queijos": "🧀", "legumes": "🥕", "verduras": "🥬", "frutas": "🍎"}
TOTAL_GRUPOS = len(ICONE_GRUPO)
COR_PONTO = {"verde": "#639922", "amarelo-alaranjado": "#EF9F27", "vermelho": "#E24B4A", "roxo": "#7F77DD",
             "branco": "#F1EFE8"}
ESTILO_CHIP = {"neutro": ("rgba(128,128,128,.14)", "inherit"), "fonte": ("#E6F1FB", "#0C447C"),
               "bom": ("#EAF3DE", "#27500A"), "aviso": ("#FAEEDA", "#633806")}


def _esc(t: str) -> str:
    return str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def _curto(nome: str, n: int = 14) -> str:
    """Cabe no quadrante: "Carne (cabrito)" vira "Cabrito"; o resto é cortado com reticências."""
    generico = nome.split(" (")[0].lower() in ("carne", "peixe", "crustáceo", "molusco")
    if generico and "(" in nome:
        nome = nome.split("(", 1)[1].rstrip(")").capitalize()
    return nome if len(nome) <= n else nome[: n - 1] + "…"


def chip(texto: str, tipo: str = "neutro", dica: str = "") -> str:
    fundo, cor = ESTILO_CHIP[tipo]
    titulo = f' title="{_esc(dica)}"' if dica else ""
    return (f'<span{titulo} style="display:inline-block;margin:0 4px 4px 0;padding:2px 10px;border-radius:999px;'
            f'font-size:13px;background:{fundo};color:{cor}">{_esc(texto)}</span>')


def pontos_de_cor(cores: list[str], sobre: dict | None = None) -> str:
    return "".join(f'<span title="{_esc(c + (": " + sobre[c] if sobre and c in sobre else ""))}" '
                   f'style="display:inline-block;width:13px;height:13px;border-radius:50%;margin-right:4px;'
                   f'vertical-align:-2px;border:1px solid rgba(128,128,128,.5);background:{COR_PONTO[c]}"></span>'
                   for c in cores if c in COR_PONTO)


def svg_pratinho(p: dict) -> str:
    """O pratinho de referência desenhado: quatro quadrantes com os alimentos e a fruta ao lado."""
    cx, cy, r = 105, 110, 92
    fatias = {"legumes": f"M{cx} {cy} L{cx} {cy - r} A{r} {r} 0 0 0 {cx - r} {cy} Z",
              "verduras": f"M{cx} {cy} L{cx - r} {cy} A{r} {r} 0 0 0 {cx} {cy + r} Z",
              "cereais": f"M{cx} {cy} L{cx} {cy - r} A{r} {r} 0 0 1 {cx + r} {cy} Z",
              "proteinas": f"M{cx} {cy} L{cx + r} {cy} A{r} {r} 0 0 1 {cx} {cy + r} Z"}
    centro = {"legumes": (62, 62), "verduras": (62, 140), "cereais": (148, 62), "proteinas": (148, 140)}
    partes = [f'<circle cx="{cx}" cy="{cy}" r="{r + 4}" fill="none" stroke="#B3B3B3"/>']
    for q, (rotulo, fundo, borda, tinta) in QUADRANTES_SVG.items():
        x, y = centro[q]
        partes.append(f'<path d="{fatias[q]}" fill="{fundo}" stroke="{borda}"/>')
        partes.append(f'<text x="{x}" y="{y}" text-anchor="middle" font-size="11" fill="{tinta}">{rotulo}</text>')
        nomes = p.get(q) or ["falta"]
        for k, nome in enumerate(nomes[:3]):
            partes.append(f'<text x="{x}" y="{y + 17 + 15 * k}" text-anchor="middle" font-size="12.5" '
                          f'font-weight="600" fill="{tinta}">{_esc(_curto(nome))}</text>')
    for k, fruta in enumerate((p.get("sobremesa") or [])[:1]):
        partes.append('<circle cx="214" cy="34" r="22" fill="#FCEBEB" stroke="#F09595"/>')
        partes.append(f'<text x="214" y="38" text-anchor="middle" font-size="10.5" fill="#791F1F">'
                      f'{_esc(_curto(fruta, 9))}</text>')
    return (f'<svg viewBox="0 0 240 210" role="img" aria-label="Pratinho de referência" '
            f'style="width:100%;max-width:260px">{"".join(partes)}</svg>')


def html_opcao(u: dict) -> str:
    """O cartão de uma opção na visão do usuário: pratinho, grupos, destaques e selos, sem números."""
    blocos = []
    if "pratinho" in u:
        selo = chip("✓ pratinho completo", "bom") if u["pratinho"]["completo"] else chip("pratinho incompleto", "aviso")
        blocos.append(f"<div>{selo}</div>{svg_pratinho(u['pratinho'])}")
    else:
        blocos.append(f'<div style="font-size:15px;margin-bottom:6px">{_esc(" · ".join(u["alimentos"]))}</div>')
    blocos.append(f'<div style="font-size:12px;opacity:.7;margin:6px 0 4px">{u["n_grupos"]} grupos alimentares</div>'
                  + "".join(chip(f"{ICONE_GRUPO.get(g, '')} {g}") for g in u["grupos_alimentares"]))
    if u["destaques"]:
        blocos.append('<div style="font-size:12px;opacity:.7;margin:6px 0 4px">Fonte de</div>'
                      + "".join(chip(d, "fonte") for d in u["destaques"]))
    selos = []
    f = u["fontes"]
    selos.append(chip("vegetal + animal" if f["vegetal"] and f["animal"] else "só vegetal" if f["vegetal"] else "animal"))
    proc = u.get("processamento") or {}
    if proc.get("ultraprocessados"):
        selos.append(chip("ultraprocessado: " + ", ".join(proc["ultraprocessados"]), "aviso",
                          "O Guia Alimentar recomenda evitar ultraprocessados."))
    elif proc.get("base_in_natura"):
        selos.append(chip("in natura", "bom", "A base são alimentos in natura ou minimamente processados."))
    if u.get("cores"):
        selos.append(chip(f"{len(u['cores'])} {'cor' if len(u['cores']) == 1 else 'cores'}", dica=", ".join(u["cores"]))
                     + pontos_de_cor(u["cores"], u.get("sobre_cores")))
    for r in u.get("regionais", []):
        selos.append(chip(f"📍 {r['alimento']} · regional do {r['regiao']}", "fonte",
                          "Alimentos regionais brasileiros (Ministério da Saúde, 2015)"))
    blocos.append(f'<div style="margin-top:8px">{"".join(selos)}</div>')
    return "".join(blocos)


def cartao_opcao(refeicao: str, n: int, op: dict) -> None:
    u = op["para_usuario"]
    if st.session_state.visao_usuario:          # o que a pessoa vê: desenho e etiquetas, sem números
        st.markdown(f"**Opção {n + 1}**")
        st.markdown(html_opcao(u), unsafe_allow_html=True)
        with st.expander("Ler em texto"):
            st.write(u["mensagem"])
    else:                                       # bancada: as contas por dentro
        t = op["totais"]
        e = t["energia_kcal"]
        st.markdown(f"**Opção {n + 1}** · {e:.0f} kcal")
        st.caption(f"carb {pct(t['carboidrato_g'], 4, e)} · prot {pct(t['proteina_g'], 4, e)} · "
                   f"gord {pct(t['gordura_g'], 9, e)} · nota {op['nota']:.2f} · bem-estar {op['bem_estar']:.2f}")
        for item in op["itens"]:
            novo = " 🆕" if item.get("novidade") else ""
            st.write(f"- *{item['grupo']}*: {item['alimento']} ({item['gramas']:.0f} g){novo}")
        st.caption(f"Grupos: {', '.join(u['grupos_alimentares'])} · destaques: {', '.join(u['destaques']) or '—'}")
    escolheu = st.button("Escolher esta", key=f"esc-{refeicao}-{n}")
    if escolheu:
        r = tarefa("escolher", {"refeicao": refeicao, "posicao": n})
        if r is not None:
            st.session_state.resumo_dia = r.get("resumo_do_dia")
            st.toast(f"Escolha registrada: o Avaliador aprendeu com a opção {n + 1} de {NOME_REFEICAO[refeicao]}.")
    with st.expander("Trocar um item (SOM)"):
        grupos = [i["grupo"] for i in op["itens"]]
        rotulo = st.selectbox("Item", grupos, key=f"grp-{refeicao}-{n}")
        grupo = GRUPO_DO_ROTULO.get(rotulo, rotulo.lower())
        chave = f"{refeicao}-{n}-{grupo}"
        if st.button("Buscar substitutos", key=f"sub-{chave}"):
            r = tarefa("substitutos", {"refeicao": refeicao, "posicao": n, "grupo": grupo, "n": 5})
            if r is not None:
                st.session_state.substitutos[chave] = r
        subs = st.session_state.substitutos.get(chave)
        if subs:
            st.caption(f"{len(subs['substitutos'])} substitutos parecidos no mapa SOM; "
                       f"{subs['barrados_pela_trava']} barrados pela trava (restrições, faixas, sódio).")
            if subs["substitutos"]:
                escolhido = st.selectbox(
                    "Trocar por", subs["substitutos"], key=f"sel-{chave}",
                    format_func=lambda x: (x["nome"] if st.session_state.visao_usuario
                                           else f"{x['nome']} ({x['gramas']:.0f} g)")
                                          + (" · comum nesta refeição" if x["comum"] else ""))
                if st.button("Trocar", key=f"tro-{chave}"):
                    r = tarefa("trocar", {"refeicao": refeicao, "posicao": n, "grupo": grupo,
                                          "codigo_novo": escolhido["codigo"]})
                    if r is not None:
                        st.session_state.dia["refeicoes"][refeicao]["opcoes"][n] = r
                        st.session_state.substitutos.pop(chave, None)
                        st.rerun()


def aba_plano() -> None:
    st.markdown(
        "**O que acontece aqui.** `POST /dia` pede ao Planejador as 3 opções de cada refeição. O **Montador** "
        "gera as combinações que cabem nas metas e nas faixas (e veta o que é restrito ou evitado), o "
        "**Avaliador** dá a nota (bandit LinUCB + bem-estar − ver menos) e mostra as 3 melhores. "
        "**Escolher** ensina o Avaliador; **Trocar** usa o mapa **SOM** para achar alimentos parecidos e só "
        "oferece os que passam na trava depois da troca.\n\n"
        "**Visão do usuário** (padrão): o que a pessoa vê, sem números de nutrientes: os grupos alimentares, se "
        "há fontes vegetais e animais, até 3 vitaminas e minerais de que a refeição é fonte (≥ 15% do valor "
        "diário da ANVISA na refeição) e o pratinho de referência no almoço e no jantar. Desligue para ver as "
        "contas que continuam por dentro (kcal, gramas, faixas, nota).")
    st.toggle("Visão do usuário (sem números)", key="visao_usuario")
    s = st.session_state.sessao
    if not s:
        st.info("Crie uma sessão na aba 1.")
        return
    painel_metas_e_preferencias(s)
    st.divider()
    c1, c2, _ = st.columns([1, 1, 3])
    if c1.button("Montar o dia", type="primary") or (st.session_state.dia is None and s):
        with st.spinner("Montando as 3 opções de cada refeição..."):
            r = tarefa("dia")
        if r is not None:
            st.session_state.dia, st.session_state.plano_desatualizado = r, False
            atualizar_preferencias(r)
    if c2.button("Próximo dia") and tarefa("novo-dia", {}) is not None:
        st.session_state.dia, st.session_state.resumo_dia = None, None
        st.rerun()
    if st.session_state.plano_desatualizado:
        st.warning("A LLM mexeu na sessão (aba 4). Clique em **Montar o dia** para ver o plano atualizado.")
    dia = st.session_state.dia
    if not dia:
        return
    st.caption(f"Dia {dia['data']}")
    for aviso in [*dia.get("avisos", []), *dia.get("avisos_metas", [])]:
        st.warning(aviso)
    for refeicao, r in dia["refeicoes"].items():
        st.subheader(NOME_REFEICAO.get(refeicao, refeicao))
        if r.get("sem_opcoes_seguras"):
            st.error(f"Sem opções seguras: {r.get('motivo')}")
            continue
        colunas = st.columns(len(r["opcoes"]) or 1)
        for n, (coluna, op) in enumerate(zip(colunas, r["opcoes"], strict=False)):
            with coluna, st.container(border=True):
                cartao_opcao(refeicao, n, op)
    st.subheader("Resumo do dia")
    resumo = st.session_state.resumo_dia
    if not resumo:
        st.caption("Escolha as opções do dia para ver quantos alimentos diferentes e de quantos grupos.")
    else:
        c1, c2, c3 = st.columns(3)
        c1.metric("Alimentos diferentes", resumo["n_alimentos"])
        c2.metric("Grupos alimentares", f"{resumo['n_grupos']} de {TOTAL_GRUPOS}")
        with c3:
            st.caption("Cores do dia")
            st.markdown(pontos_de_cor(resumo.get("cores", [])) or "—", unsafe_allow_html=True)
        marcadores = ["feijão", "frutas frescas", "verduras e/ou legumes"]
        html = "".join(chip(("✓ " if m in resumo.get("marcadores_saudaveis", []) else "✗ ") + m,
                            "bom" if m in resumo.get("marcadores_saudaveis", []) else "aviso") for m in marcadores)
        html += "".join(chip("⚠ " + m, "aviso") for m in resumo.get("marcadores_nao_saudaveis", []))
        html += "".join(chip(f"📍 {r['alimento']} · {r['regiao']}", "fonte") for r in resumo.get("regionais", []))
        st.caption("Marcadores de alimentação do SUS")
        st.markdown(html, unsafe_allow_html=True)
        if resumo["faltam"]:
            st.caption(f"Faltam escolher: {', '.join(resumo['faltam'])}")
        with st.expander("Ler em texto"):
            st.write(resumo["mensagem"])


# ---------------------------------------------------------------- 4. conversa com a LLM
def aba_conversa() -> None:
    st.markdown(
        "**O que acontece aqui.** Cada mensagem vai para o servidor da LLM do Montador (`POST /chat` em "
        f"`{AGENTE}`), que roda o agente (gpt-4o-mini) sobre a sessão criada na aba 1. A LLM **não inventa "
        "alimentos nem decide sozinha**: ela só age chamando ferramentas, que são as mesmas rotas da API "
        "(opções, troca pelo SOM, escolher, evitar, ver menos...). Abaixo de cada resposta aparece o que ela "
        "chamou e o que a API devolveu, para você conferir se o que ela disse bate com o que foi feito.")
    s = st.session_state.sessao
    if not s:
        st.info("Crie uma sessão na aba 1.")
        return
    if not agente_no_ar():
        st.error("O servidor da LLM está fora do ar. Suba com o demo/subir_demo.sh (precisa da OPENAI_API_KEY).")
        return
    st.caption("Sugestões para testar: \"quais as opções do almoço?\", \"troca o arroz da opção 2\", "
               "\"não quero mais limão\", \"não curto muito batata\", \"tenho refluxo, o que eu tiro?\", "
               "\"por que não aparece laranja?\"")
    for msg in st.session_state.conversa:
        with st.chat_message(msg["papel"]):
            st.markdown(msg["texto"])
            if msg.get("tarefas"):
                with st.expander(f"Ferramentas chamadas ({len(msg['tarefas'])})"):
                    for t in msg["tarefas"]:
                        st.markdown(f"**{t['ferramenta']}** `{json.dumps(t['entrada'], ensure_ascii=False)}`")
                        st.json(t["resultado"], expanded=False)
            elif msg["papel"] == "assistant":
                st.caption("Nenhuma ferramenta chamada nesta resposta.")
    pergunta = st.chat_input("Fale com o Montador")
    if not pergunta:
        return
    st.session_state.conversa.append({"papel": "user", "texto": pergunta})
    historico = [*st.session_state.historico_llm, {"role": "user", "content": pergunta}]
    with st.spinner("A LLM está pensando e chamando ferramentas..."):
        status, r = chamar("POST", f"{AGENTE}/chat", {"sessao_id": s["sessao_id"], "mensagens": historico})
    if status != 200:
        st.session_state.conversa.pop()
        detalhe = (r.get("erro") or r.get("detail")) if isinstance(r, dict) else r
        st.error(f"Erro {status} no servidor da LLM: {detalhe}")
        return
    st.session_state.historico_llm = [*historico, *r["mensagens"]]
    st.session_state.conversa.append({"papel": "assistant", "texto": r["texto"] or "(sem texto)",
                                      "tarefas": r["tarefas"]})
    if r["tarefas"]:
        st.session_state.plano_desatualizado = True
        for t in r["tarefas"]:
            atualizar_preferencias(t["resultado"])
    st.rerun()


# ---------------------------------------------------------------- 5. estado salvo
def aba_estado() -> None:
    st.markdown(
        "**O que aparece aqui.** `GET /estado` devolve o que precisa ser salvo por pessoa entre um dia e "
        "outro: o aprendizado do Avaliador (matrizes A e b do bandit, por refeição) e os pedidos feitos na "
        "conversa (`_preferencias`). Os pedidos do Guardião não entram: eles chegam de novo no cadastro. "
        "O botão abaixo recria a sessão com o mesmo cadastro e este estado, como o app faria no dia seguinte.")
    s = st.session_state.sessao
    if not s:
        st.info("Crie uma sessão na aba 1.")
        return
    status, estado = chamar("GET", f"{API}/montador/sessoes/{s['sessao_id']}/estado")
    if status != 200:
        mostrar_erro(status, estado)
        return
    refeicoes = [k for k in estado if not k.startswith("_")]
    st.write(f"Refeições no estado (A e b do bandit de cada uma): {', '.join(refeicoes) or 'nenhuma ainda'}. "
             "O aprendizado muda quando você clica em **Escolher esta** na aba 3.")
    if "_preferencias" in estado:
        st.write("Pedidos da conversa salvos:")
        st.json(estado["_preferencias"])
    with st.expander("JSON completo"):
        st.json(estado, expanded=False)
    if st.button("Recriar a sessão com este estado"):
        cad = {k: v for k, v in st.session_state.cadastro.items() if not k.startswith("_")}
        enviar_cadastro(cad, st.session_state.cadastro["_data"], st.session_state.cadastro["_chave"], estado,
                        regiao_origem=st.session_state.cadastro.get("_origem"))


def aba_mlops() -> None:
    st.markdown(
        "**O que aparece aqui.** `GET /versoes` diz com que matriz, fichas, dados do Planejador e modelos a API "
        "está rodando (cada sessão guarda o id dessas versões). `GET /metricas` conta o que aconteceu desde que "
        "a API subiu. O histórico completo fica em `.mlops/eventos/`; o relatório sai com "
        "`cd apps/ai-api && uv run python scripts/relatorio_mlops.py --pasta ../../.mlops`.")
    status, v = chamar("GET", f"{API}/versoes", espera=10)
    if status != 200:
        mostrar_erro(status, v)
        return
    st.subheader(f"Versões · id `{v['id']}`")
    st.write(f"Commit `{v['commit']}` · RAG {'ligado' if v['rag_ligado'] else 'desligado'}")
    st.dataframe([{"o quê": k, "hash": h} for k, h in v["dados"].items()], hide_index=True)
    st.json(v["modelos"], expanded=False)
    status, m = chamar("GET", f"{API}/metricas", espera=10)
    if status != 200:
        mostrar_erro(status, m)
        return
    st.subheader("Métricas desde " + m["desde"].replace("T", " "))
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Refeições mostradas", m["refeicoes_mostradas"])
    c2.metric("Sem opção segura", m["refeicoes_sem_opcao_segura"])
    taxa = m["taxa_escolha_maior_nota"]
    c3.metric("Escolheu a de maior nota", "—" if taxa is None else f"{taxa:.0%}",
              help="Com 3 opções, escolher ao acaso dá cerca de 33%.")
    c4.metric("Estados recuperados", m["estados_recuperados"])
    st.write("Status do Guardião:", m["guardiao_status"] or "nenhum cadastro ainda")
    if m["latencia"]:
        st.dataframe([{"rota": r, **d} for r, d in m["latencia"].items()], hide_index=True)


# ---------------------------------------------------------------- página
def main() -> None:
    st.set_page_config(page_title="RatatouilleIA · bancada de testes", page_icon="🥗", layout="wide")
    iniciar_estado()
    diag = diagnostico()
    barra_lateral(diag)
    st.title("RatatouilleIA · do cadastro ao prato")
    st.caption("cadastro → Guardião → adaptador → Planejador (Montador, Avaliador, SOM) → conversa com a LLM")
    abas = st.tabs(["1 · Cadastro", "2 · Guardião", "3 · Plano do dia", "4 · Conversa com a LLM",
                    "5 · Estado salvo", "6 · MLOps"])
    with abas[0]:
        aba_cadastro(diag)
    with abas[1]:
        aba_guardiao()
    with abas[2]:
        aba_plano()
    with abas[3]:
        aba_conversa()
    with abas[4]:
        aba_estado()
    with abas[5]:
        aba_mlops()


main()
