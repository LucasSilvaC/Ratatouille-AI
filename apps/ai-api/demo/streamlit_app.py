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
ESTILOS = ["onivora", "semivegetariana", "ovolactovegetariana", "lactovegetariana", "vegana", "pescetariana",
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
                "nao_gosta": nao_gosta}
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


QUADRANTE = {"cereais": "🌾 Cereais", "proteinas": "🍗 Proteínas", "legumes": "🥕 Legumes", "verduras": "🥬 Verduras"}


def pratinho(p: dict) -> None:
    """Os quatro quadrantes do pratinho de referência e a fruta de sobremesa."""
    c1, c2 = st.columns(2)
    for coluna, quadrantes in ((c1, ("legumes", "verduras")), (c2, ("cereais", "proteinas"))):
        for q in quadrantes:
            coluna.markdown(f"{QUADRANTE[q]}: {', '.join(p[q]) or '—'}")
    if p.get("sobremesa"):
        st.markdown(f"🍊 Sobremesa: {', '.join(p['sobremesa'])}")


def cartao_opcao(refeicao: str, n: int, op: dict) -> None:
    u = op["para_usuario"]
    if st.session_state.visao_usuario:          # o que a pessoa vê: sem números
        st.markdown(f"**Opção {n + 1}:** {', '.join(u['alimentos'])}")
        st.write(u["mensagem"])
        if "pratinho" in u:
            pratinho(u["pratinho"])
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
        st.success(resumo["mensagem"])
        st.caption(f"Grupos: {', '.join(resumo['grupos_alimentares'])}"
                   + (f" · faltam escolher: {', '.join(resumo['faltam'])}" if resumo["faltam"] else ""))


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


# ---------------------------------------------------------------- página
def main() -> None:
    st.set_page_config(page_title="RatatouilleIA · bancada de testes", page_icon="🥗", layout="wide")
    iniciar_estado()
    diag = diagnostico()
    barra_lateral(diag)
    st.title("RatatouilleIA · do cadastro ao prato")
    st.caption("cadastro → Guardião → adaptador → Planejador (Montador, Avaliador, SOM) → conversa com a LLM")
    abas = st.tabs(["1 · Cadastro", "2 · Guardião", "3 · Plano do dia", "4 · Conversa com a LLM",
                    "5 · Estado salvo"])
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


main()
