# Guardião e Nutripédia

Pacote Python importado exclusivamente pela API Django. Depende do Planejador atual,
sem servidor HTTP próprio e sem dependência de `example`.

O Guardião valida o cadastro, aplica políticas aprovadas no servidor e preserva evidências,
avisos e pendências. Sugestões do modelo são rascunhos e não autorizam atendimento.
Sugestões negativas ou inconclusivas mantêm o fluxo pendente mesmo se uma política permitir.
As fichas são material de referência com revisão nutricional pendente; a matriz histórica
não comprova validação clínica. Sua ativação é responsabilidade da configuração do servidor.

Instalação pela raiz: `python -m pip install -e packages/agents/agent-planejador -e "packages/agents/agent-guardiao[dev,evaluation]"`.
Testes: `python -m pytest packages/agents/agent-guardiao/tests`.
Os extras `rag` e `llm` são opcionais; os testes não chamam provedores reais.
Configuração operacional permanece em `infra/.env`. `GUARDIAO_RAG_HABILITADO=true` habilita
consulta no adaptador Django quando os extras e as chaves do servidor estiverem disponíveis.
`GUARDIAO_EXTRACAO_HABILITADA=true` permite sugestões estruturadas opcionais.
Sem os extras pesados, o núcleo determinístico e os consultores injetados continuam utilizáveis.

A entrada preserva os limites atuais do cadastro Django: peso de 30 a 300 kg.
O IMC continua bloqueando atendimento fora de 18,5 (inclusivo) a 35 (exclusivo).
A data de referência pode ser injetada para avaliação reproduzível.

Os documentos em `docs/` e resultados em `evals/` preservam a origem `4cc7aaf`;
suas descrições históricas não substituem o contrato atual de políticas aprovadas.

`NUTRIPEDIA_DADOS` define as pastas `pdfs/` e `indice/` graváveis; não altera
as fichas distribuídas no pacote. `RATATOUILLE_FICHAS_DIR` permite configurar
outra pasta de fichas no servidor. `RATATOUILLE_MATRIZ_POLITICAS` aponta um catálogo
aprovado alternativo. Nenhum desses caminhos vem de requisições do cliente.
O índice compara hashes do conteúdo de PDFs/fichas e a identidade/dimensão do
modelo de embeddings; alterações de tamanho idêntico também invalidam o cache.
