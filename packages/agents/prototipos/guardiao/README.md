# Protótipo do Guardião

Protótipo do cadastro/triagem com o caminho da informação pelo Guardião. **Não está
integrado** ao web-app, à Nutripédia nem ao Planejador de `packages/recommendation`. Os
ingredientes e pratos são fictícios.

| Arquivo             | O que é                                                                |
| ------------------- | ---------------------------------------------------------------------- |
| `guardiao.ipynb`    | Guardião em Python, passo a passo, com o exemplo da Ana e outros casos |
| `cadastro.html`     | A versão original em página única: formulário + simulação do fluxo     |
| `fluxo_guardiao.md` | Fluxo revisado do Guardião (Mermaid) e o que mudou em relação à lousa  |
| `lousa_guardiao.md` | Transcrição da lousa 1 do Guardião (Mermaid), com leituras incertas    |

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

## Abrir o HTML

Abra `cadastro.html` no navegador. O diagrama usa o Mermaid por CDN, então precisa de
internet; sem ela, a linha do tempo da simulação continua funcionando. A chave de LLM (Azure
OpenAI ou OpenAI) é opcional, fica na memória da aba e é enviada direto do navegador ao
provedor. Não use uma chave de produção.

## O que o protótipo já decide em código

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
