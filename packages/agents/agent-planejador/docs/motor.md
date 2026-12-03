# Recomendação alimentar (`ratatouille-agents`)

Motor Python determinístico de **planejamento alimentar diário por ingredientes** do RatatouilleAI. É independente de Next.js, FastAPI e provedores de LLM.

## O que este pacote é (e o que não é)

- **Não é um agente baseado em LLM:** nenhum modelo de linguagem participa das decisões e não há conexão com APIs externas de IA.
- **Não interpreta texto livre:** espera receber uma entrada estruturada (descrita em `src/ratatouille_agents/agents/planejador/data/entrada_planejador.schema.json`), previamente traduzida por um formulário ou roteador/chatbot. Nomes de restrição fora das listas fechadas levantam `EntradaInvalida`.
- **É um pipeline determinístico com ML clássico local:** combina regras nutricionais, ajuste linear de porções, um bandit contextual (`LinUCB`) que aprende com as escolhas do usuário e um Mapa Auto-Organizável (`SOM`) para substituição de ingredientes, usando apenas `numpy` e `pandas`.

## Como funciona o fluxo (`Planejador`)

Para cada refeição (`cafe_da_manha`, `almoco`, `lanche`, `jantar`), o [`planejador.py`](../src/ratatouille_agents/agents/planejador/agent.py) executa:

1. **Metas nutricionais ([`regras_nutricionais/metas_dri.py`](../src/ratatouille_agents/agents/planejador/tools/regras_nutricionais/metas_dri.py)):** calcula metas de energia, macronutrientes, fibra, sódio e água para adultos pelas DRI (métodos `"eer2023"` ou `"anjos"`). Perfis fora do escopo (menores de 19 anos, gestantes e lactantes) levantam `ForaDoEscopo`.
2. **Restrições e segurança ([`regras_nutricionais/restricoes_alimentares.py`](../src/ratatouille_agents/agents/planejador/tools/regras_nutricionais/restricoes_alimentares.py) e [`regras_nutricionais/validador_seguranca.py`](../src/ratatouille_agents/agents/planejador/tools/regras_nutricionais/validador_seguranca.py)):** aplica o contrato fechado de restrições (`RESTRICAO`) e incompatibilidades no mesmo prato (`TIPOS` / `nao_misturar`) usando colunas da TBCA e filtros no nome do alimento.
3. **Montagem e ajuste de porções ([`geracao_cardapio/montador_combinacoes.py`](../src/ratatouille_agents/agents/planejador/tools/geracao_cardapio/montador_combinacoes.py)):** combina alimentos da despensa (`dados/despensa.csv`, com base na POF 2017–2018 e nutrientes da TBCA) e ajusta as gramas (de 5 em 5 g) para atingir a meta calórica dentro das faixas AMDR, mínimo de frutas/legumes da OMS e limite de sódio.
4. **Avaliação, nota e aprendizado ([`geracao_cardapio/avaliador_opcoes.py`](../src/ratatouille_agents/agents/planejador/tools/geracao_cardapio/avaliador_opcoes.py), [`regras_nutricionais/pontuador_nutricional.py`](../src/ratatouille_agents/agents/planejador/tools/regras_nutricionais/pontuador_nutricional.py), [`geracao_cardapio/seletor_variedade.py`](../src/ratatouille_agents/agents/planejador/tools/geracao_cardapio/seletor_variedade.py) e [`personalizacao_ml/preferencias_linucb.py`](../src/ratatouille_agents/agents/planejador/tools/personalizacao_ml/preferencias_linucb.py)):** aplica a trava final (alérgenos, "não gosta" e sódio), calcula a nota de bem-estar e usa **LinUCB** para escolher 3 opções variadas e aprender com a escolha do usuário (`p.escolher(...)` / `p.estado()`).
5. **Substituição de ingredientes ([`personalizacao_ml/substituicao_som.py`](../src/ratatouille_agents/agents/planejador/tools/personalizacao_ml/substituicao_som.py)):** o `Substituidor` usa um **SOM 10×10** pré-treinado (`dados/som_tbca.npz` e `dados/tbca_som.csv`) para sugerir e trocar alimentos por outros de perfil nutricional próximo, respeitando as restrições do perfil.

## Alergia à proteína do leite

Para perfis com APLV, inclua `alergia_leite` em `restricoes`. O filtro exclui ingredientes com
sinais de leite ou derivados, incluindo produtos zero lactose que contenham leite, e veta itens
sem valor utilizável em `alergeno_leite`. Nos catálogos atuais, o valor `0` indica que o
alérgeno não foi detectado pela classificação do catálogo. Os dados não verificam traços ou
contaminação cruzada.

## Execução e infraestrutura

O consumidor importa `Planejador` de `ratatouille_agents.agents.planejador`
e chama seus métodos no próprio processo, ou usa a CLI `planejador` descrita no
[guia dos agentes](../README.md). Não há servidor HTTP ou worker. O script
`packages/agents/agent-planejador/scripts/treinar_som.py` executa treinamento pontual e não precisa
ficar rodando para usar o planejador com os artefatos disponíveis.

## Status

Implementação inicial em `src/` com suíte de testes em `tests/`; ainda não integrada ao web-app (`apps/web`). As regras nutricionais exigem especificação e validação profissional antes de qualquer uso clínico.
