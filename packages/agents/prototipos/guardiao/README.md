# Protótipo do Guardião

Protótipo do cadastro/triagem com o caminho da informação pelo Guardião. O formulário
local consulta a Nutripédia; o protótipo ainda não está integrado ao web-app nem ao
Planejador de `packages/recommendation`. Os ingredientes e pratos são fictícios.

| Arquivo             | O que é                                                                |
| ------------------- | ---------------------------------------------------------------------- |
| `guardiao.ipynb`    | Guardião em Python, passo a passo, com o exemplo da Ana e outros casos |
| `cadastro.html`     | Formulário frontend que envia o cadastro à API Python local             |
| `servidor_local.py` | Servidor local para o formulário e a API do Guardião                    |
| `cadastro_prototipo_legado.html` | Versão anterior, com simulação própria em JavaScript |
| `testar_backend_guardiao.ipynb` | Testes manuais do núcleo Python atual com entrada e saída JSON |
| `testar_backend_guardiao.py` | Entrada interativa pelo terminal para testar o núcleo Python atual |
| `fluxo_guardiao.md` | Fluxo revisado do Guardião (Mermaid) e o que mudou em relação à lousa  |
| `lousa_guardiao.md` | Transcrição da lousa 1 do Guardião (Mermaid), com leituras incertas    |

## Formulário integrado ao backend Python

Na raiz do repositório, execute:

```powershell
.\.venv\Scripts\python.exe .\packages\agents\prototipos\guardiao\servidor_local.py
```

Depois abra `http://127.0.0.1:8765` no navegador. Mantenha o terminal aberto enquanto
testa; `Ctrl+C` encerra o servidor. Não abra `cadastro.html` diretamente como arquivo: o
formulário precisa do servidor local para enviar os dados ao Python.

O formulário coleta os dados e o backend faz a validação estrutural e a consolidação.
Quando houver alergias, intolerâncias ou condições, o backend consulta a Nutripédia e mostra
a resposta gerada e suas fontes. Com `OPENAI_API_KEY` configurada, o GPT-6 Luna também gera
uma sugestão estruturada de classificação e regras, com fontes vinculadas. Essa sugestão é
um rascunho não aprovado: não substitui a política estruturada das fichas, não altera as
regras de segurança e não libera o atendimento. As declarações continuam `PENDENTE`; este
protótipo não gera cardápio nem oferece liberação clínica.
Gestação e amamentação ainda não fazem parte do contrato deste teste.

Para habilitar as consultas e a extração de sugestões, instale as dependências na raiz do
repositório e configure `GEMINI_API_KEY` e `OPENAI_API_KEY` em `infra/.env`:

```powershell
.\.venv\Scripts\python.exe -m pip install -e "packages/agents[rag,openai]"
```

O índice é criado na primeira consulta com as fichas versionadas e os PDFs locais disponíveis.
Sem a chave Gemini, sem as dependências RAG ou se o provedor estiver indisponível, o Guardião
mostra um alerta e mantém o atendimento pendente. Sem a chave OpenAI ou se o Luna estiver
indisponível, a sugestão não é gerada e o resultado informa a falha, sem liberar o caso.
Use somente dados fictícios; somente as declarações consultadas e os trechos retornados pela
Nutripédia são enviados aos provedores, não o nome ou o restante do cadastro.

O notebook `testar_backend_guardiao.ipynb` é separado do protótipo antigo: importa o núcleo
atual de `packages/agents/src/ratatouille_agents/agents/guardiao.py`, permite editar um
cadastro fictício e mostra o JSON produzido. Ele não chama LLM, Nutripédia ou Planejador.

## Testar pelo terminal

Na pasta `packages/agents`, execute:

```powershell
.venv\Scripts\python.exe prototipos\guardiao\testar_backend_guardiao.py
```

O script pergunta os dados no terminal e imprime o resultado JSON. A resposta do RAG e os
sinais de bloqueio, risco e cuidados são cenários inseridos manualmente para testar a
consolidação; não são análises clínicas nem chamadas aos serviços reais. Use dados fictícios.

## Notebook

O `guardiao.ipynb` tem as mesmas regras do `cadastro.html`, em células que podem ser lidas e
alteradas uma a uma. Ele já está salvo com as saídas, então dá para ler direto no GitHub.
Para rodar, na pasta `packages/agents`:

```powershell
.venv\Scripts\python.exe -m pip install -e ".[rag]" jupyter
.venv\Scripts\jupyter.exe lab prototipos\guardiao\guardiao.ipynb
```

O núcleo usa só a biblioteca padrão do Python. O LLM é opcional e só traduz o texto livre
para as listas fechadas: com `GEMINI_API_KEY` em `infra/.env`, usa o Gemini (os mesmos
modelos da Nutripédia); sem chave ou com `USAR_LLM = False`, usa um dicionário local. O texto
livre vai para o Google, então não use dados reais de pessoas.

## Protótipo HTML legado

`cadastro_prototipo_legado.html` mantém a demonstração original e suas regras JavaScript; ela
não chama o backend Python atual. A chave de LLM configurada nessa página é enviada do
navegador diretamente ao provedor. Não use uma chave real ou dados pessoais nela.

## Regras mantidas apenas no protótipo legado

Os pontos abaixo descrevem `cadastro_prototipo_legado.html` e `guardiao.ipynb`. Eles não são
executados pelo formulário `cadastro.html` integrado ao backend Python.

- Bloqueios iniciais: menor de 19 anos, gestante, amamentando.
- Status das 25 condições conforme a planilha de mapeamento (pior status vence).
- Alergia digitada fora da lista fechada bloqueia; intolerância digitada vira PARCIAL.
- O LLM só sugere IDs das listas; IDs inventados são descartados e o usuário confirma.
- Ingrediente sem metadado de alergênico é tratado como violação.
- Disclaimer de contaminação cruzada quando há alergia.
- No máximo 3 tentativas por refeição; depois, plano seguro padrão.

## Pontos a resolver antes de virar produto

- **Alergia ao leite (APLV) está mapeada para `sem_lactose`.** Isso não é seguro: produto
  zero lactose pode ter proteína do leite. O protótipo mostra um aviso, mas o schema do
  Montador precisa de uma restrição própria (por exemplo, `alergia_leite`).
- Alergia a trigo, centeio, cevada ou aveia vira `celiaco` (exclui todo glúten). É seguro,
  porém mais restritivo que o necessário; falta uma restrição por cereal.
- As regras e listas estão dentro do notebook e do HTML. Para o Guardião real, elas devem
  sair para uma tabela versionada lida em código, e o catálogo fictício deve ser trocado pela
  TBCA com a tabela de alergênicos.
- A camada LLM + Nutripédia (instruções por doença, com fonte, que só pode apertar as regras)
  ainda não existe.
- O HTML carrega o Mermaid sem versão exata (`mermaid@11`).
