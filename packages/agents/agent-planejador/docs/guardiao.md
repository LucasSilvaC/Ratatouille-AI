# Guardião — visão do agente

**Estado:** nucleo do Guardiao e ponte experimental com o Planejador implementados em packages/agents e apps/ai-api. Escolhas conhecidas usam mapeamentos deterministas; condicoes de saude podem gerar regras operacionais limitadas a IDs validos e trechos recuperados. A matriz manual continua fornecendo politicas e vetos. Este fluxo nao representa validacao clinica.

## 1. Objetivo

O Guardião analisa o cadastro alimentar, identifica riscos relevantes, consolida restrições
e informa se o sistema pode prosseguir com o planejamento. Sua saída deve permitir que os
demais componentes, especialmente o Montador de refeições, apliquem as restrições de forma
consistente.

O objetivo é reduzir riscos por meio de validações e encaminhamentos explícitos. O sistema
não pode garantir segurança alimentar em todas as situações, por exemplo, quando os dados
dos ingredientes estão incompletos ou há risco de contaminação cruzada.

## 2. Ambiente e tecnologias

- **Python:** linguagem da lógica do Guardião, dentro do pacote `packages/agents`.
- **VS Code Desktop:** ambiente de desenvolvimento, não dependência de execução.
- **venv:** ambiente virtual isolado para desenvolver e testar o pacote.
- **Pydantic:** modelagem e validação estrutural dos dados de entrada e saída; isso não
  substitui a validação das regras de segurança.
- **LLM:** extrai propostas estruturadas de trechos recuperados. IDs passam por validacao deterministica; a proposta nao pode ignorar veto manual ou regra de seguranca.
- **RAG:** consulta compartilhada à base científica e técnica por meio da Nutripédia, com
  fontes preservadas.
- **pytest:** testes automatizados para validar regras, fluxos e casos de borda.
- **JSON:** formato dos contratos de entrada e saída entre componentes e agentes.
- **Orquestração:** fluxo explícito em Python, sem CrewAI ou outro framework de orquestração
  nesta primeira implementação.

O pacote `packages/agents` já declara compatibilidade com Python 3.11 ou superior. A extração
usa a API OpenAI, modelo `gpt-6-luna`, e a chave `OPENAI_API_KEY` configurada no ambiente do
servidor ou em `infra/.env`.

## 3. Princípios de decisão

- Regras determinísticas implementam decisões conhecidas e validadas.
- RAG fornece evidencias; o LLM pode propor regra operacional com citacao e IDs conhecidos. A matriz pode acrescentar decisoes e vetos, mas nao precisa repetir mapeamentos deterministas.
- Condições já validadas como fora do escopo bloqueiam o plano automático por regra
  determinística; a classificação preliminar do protótipo ainda precisa de validação.
- O LLM pode vetar a continuação do planejamento diante de um possível risco novo ou
  ambíguo. A recomendação não pode ser ignorada por não haver uma regra Python correspondente:
  no mínimo, deve tornar o resultado `PENDENTE` e interromper a geração do plano.
- Esse veto é monotônico: o LLM pode tornar o fluxo mais restritivo, mas nunca remover uma
  restrição determinística nem liberar um caso já bloqueado.
- O veto não é um diagnóstico nem, por si só, uma decisão definitiva de que o produto não
  atende a pessoa. Um risco novo não resolvido impede a geração do plano automático e orienta
  a pessoa a buscar avaliação médica adequada. Não haverá fila de revisão profissional dentro
  do app na primeira versão.
- Uma resposta do usuário pode esclarecer um dado cadastral, mas não valida uma condição
  clínica nem reverte sozinha um alerta de segurança.
- Uma sugestao do LLM ou evidencia do RAG nao pode remover restricao obrigatoria nem ignorar veto explicito. Sem regra citada executavel ou com incerteza, o caso permanece pendente.
- Falta de evidência, conflito ou incerteza relevante deve resultar em uma ação explícita,
  como pedir esclarecimento ou interromper o planejamento.

## 4. Relação com a Nutripédia

A Nutripédia será a capacidade RAG compartilhada do backend Python, consultável pelo
Guardião e por outros agentes. A implementação atual está em
`src/ratatouille_agents/tools/nutripedia`; isso descreve sua localização técnica, não limita
seu papel arquitetural a uma ferramenta exclusiva do Guardião.

As fichas pesquisadas de doenças, alergias e intolerâncias contêm uma classificação de
atendimento que representa uma política aprovada pelo produto. Ela não deve ser confundida
com uma conclusão clínica. A resposta precisa preservar esse status, sua justificativa e as
fontes clínicas separadamente; o Python aplica a política. Respostas geradas em texto livre
podem apoiar explicações e sinalizar pontos que merecem revisão, mas não substituem a
classificação registrada nem as regras determinísticas de segurança. Consultas devem
minimizar dados pessoais e incluir somente o contexto necessário.

Quando uma condição corresponder com segurança a uma ficha cuja política aprovada seja
`NÃO ATENDE`, o Python deve consolidar `NAO_PERMITIDO`; isso não fica a critério da LLM.
A LLM pode ajudar a interpretar o texto informado e localizar a ficha, mas não pode ignorar
nem substituir o status de política. Se a correspondência for ambígua, a ficha estiver
indisponível ou houver conflito relevante, o resultado é `PENDENTE`, não uma liberação
automática.

Na API, a Nutripedia retorna texto e trechos para cada declaracao. Com RAG e chave OpenAI configurados, o GPT-6 Luna pode extrair regra para condicao de saude quando cita trecho, sugere ATENDE e retorna IDs existentes. O Guardiao mantem evidencia, sugestao e regra em campos separados; o adaptador valida IDs antes do envio. Vetos manuais NAO_ATENDE prevalecem. Alergias e intolerancias conhecidas usam mapeamentos deterministas; termos sem regra executavel continuam pendentes.

Os requisitos de integração estão em
[`contrato-rag-guardiao.md`](contrato-rag-guardiao.md). A implementação do RAG é de
responsabilidade de outra pessoa e não será alterada pelo trabalho do Guardião.

### Estado do protótipo e avaliação manual — 2026-12-08

O fluxo local usa os contratos em guardiao.py e guardiao_api.py; a API chama o extrator em guardiao_llm.py quando o RAG esta ativo. Regras operacionais guardam fontes e IDs sugeridos separadamente da politica manual.

A avaliação em lote está em [`../evals/guardiao/avaliar.py`](../evals/guardiao/avaliar.py).
As cinco expectativas manuais informadas para Retocolite ulcerativa, Cirrose,
Fenilcetonúria, Disfagia e Pós-bariátrica estão em
[`../evals/guardiao/expectativas_manuais.json`](../evals/guardiao/expectativas_manuais.json).
Elas são referências de teste, não política ativa. A comparação marca Disfagia e
Pós-bariátrica como divergências observadas; as outras três ficam sem avaliação do Luna por
falta de cobertura/fontes da Nutripédia. Não foi feita uma nova chamada paga aos modelos
para registrar essas anotações.

A cópia sanitizada da planilha de avaliação fica em
[`../evals/guardiao/resultados/avaliacao_guardiao_20261207_153833_sanitizada.xlsx`](../evals/guardiao/resultados/avaliacao_guardiao_20261207_153833_sanitizada.xlsx)
e está versionada. A planilha local completa, com trechos de referência, fica na mesma pasta
de resultados e não é versionada.

O contrato de entrada atual do Planejador e os testes da branch do Montador estão descritos em
[`contrato-guardiao-planejador.md`](contrato-guardiao-planejador.md). Eles permitem testar o
Montador com JSON construído para o schema, mas ainda não testam a conversão de um resultado
real do Guardião.

O arquivo editavel para decisoes manuais e [matriz_politicas_guardiao.csv](../evals/guardiao/matriz_politicas_guardiao.csv). Ele pode vetar atendimento ou vincular fichas revisadas. Mapeamentos deterministas e regras extraidas de fontes citadas sao caminhos adicionais, sujeitos a validacao de IDs e a barreira de status.

Proxima etapa: ampliar cobertura de fontes e mapeamentos e avaliar casos de borda antes de conectar esta ponte ao web-app. PENDENTE e NAO_PERMITIDO nunca geram plano.

## 5. Fluxo conceitual inicial

1. Receber o cadastro e validar formato e campos obrigatórios.
2. Aplicar regras determinísticas para riscos conhecidos.
3. Consultar a Nutripédia quando for necessário contexto baseado na bibliografia.
4. Transformar possíveis riscos novos, ambiguidades ou conflitos em alertas e ações
   explícitas; não tratá-los como autorização automática. Se o risco não puder ser resolvido,
   marcar como `PENDENTE`, não gerar o plano automático e orientar a pessoa a buscar avaliação
   médica adequada.
5. Consolidar o status, as restrições, os motivos, as evidências/fontes disponíveis, os avisos
   e os próximos passos em uma saída estruturada.
6. Somente se o status permitir o planejamento (`PERMITIDO` ou `COM_CUIDADOS`), entregar as
   restrições ao Montador, que também deve validá-las em código. Em `PENDENTE` ou
   `NAO_PERMITIDO`, não gerar nem solicitar um plano.

Este fluxo é preliminar. Os campos de entrada e o contrato de saída ainda serão definidos;
os estados de decisão estão descritos na seção 6.

## 6. Decisão de atendimento

| Status          | Significado e comportamento                                                                                                                                                                                      |
| --------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `PERMITIDO`     | Atendimento liberado; não há risco impeditivo pendente nem cuidado especial obrigatório.                                                                                                                         |
| `COM_CUIDADOS`  | Atendimento liberado com restrições e orientações explícitas. As restrições obrigatórias precisam ser aplicáveis pelo Planejador; avisos não substituem filtros.                                                 |
| `PENDENTE`      | Há informação insuficiente, ambiguidade, risco novo não resolvido ou falha/conflito relevante numa consulta necessária ao RAG. O planejamento automático fica suspenso até esclarecimento ou avaliação adequada. |
| `NAO_PERMITIDO` | Atendimento bloqueado por política de produto ou critério determinístico aprovado. Não é uma conclusão clínica e não deve ser definido apenas por uma saída não validada do LLM.                                 |

Uma recomendação do LLM para bloquear por um risco novo não pode ser descartada só porque
Python ainda não tem uma regra para esse caso. Python deve consolidá-la, no mínimo, como
`PENDENTE`, sem gerar o plano e com orientação para avaliação médica específica. Isso bloqueia
operacionalmente o planejamento naquele momento, mas não equivale a `NAO_PERMITIDO`: o caso
não foi declarado definitivamente fora do escopo do produto.

Uma falha ou inconsistência relevante numa consulta necessária ao RAG também não libera
automaticamente o atendimento; o resultado fica `PENDENTE`, com o motivo registrado. A saída
deve apresentar a justificativa e as evidências/fontes disponíveis, sem inventar evidências.
Uma declaração do usuário, por si só, não valida uma condição clínica nem remove um alerta.

O resultado `PENDENTE` deve conter pelo menos um impedimento em aberto. Os demais status não
podem conter impedimentos em aberto; perguntas e respostas já resolvidas podem permanecer no
histórico.

- O Guardião será implementado em Python dentro de `packages/agents`.
- A Nutripédia será compartilhada no mesmo backend; não será necessário criar um serviço
  separado nesta etapa.
- Regras conhecidas ficam em código determinístico; IA e RAG apoiam interpretação e
  identificação de possíveis riscos não previstos.
- O LLM pode pausar o fluxo para esclarecimento ou avaliação, mas não emitir sozinho um
  `NAO_PERMITIDO` clínico definitivo.
- Não haverá fila de revisão profissional dentro do app na primeira versão. Riscos não
  resolvidos impedem a geração do plano automático e levam a uma orientação para procurar
  avaliação médica adequada.
- Incertezas relevantes não devem resultar em liberação silenciosa.
- O Guardião reduz riscos, mas não promete garantir ausência de risco alimentar.
- A primeira implementação será orquestrada diretamente em Python, sem framework multiagente.

## 7. Interação com o usuário e processamento iterativo

O Guardião pode precisar de mais de uma execução para concluir a análise. Quando faltar um
dado que a própria pessoa possa esclarecer, o fluxo registra o caso como pendente, formula
uma pergunta objetiva e reavalia o cadastro depois da resposta.

```mermaid
flowchart TD
    A[Receber cadastro] --> B[Validar dados e aplicar regras conhecidas]
    B --> C[Analisar riscos com LLM e RAG quando necessário]
    C --> D{Falta informação esclarecível?}
    D -->|Não| E[Consolidar status e resultado]
    D -->|Sim| J{Já houve 3 rodadas?}
    J -->|Não| F[Formular pergunta de esclarecimento]
    J -->|Sim| H[PENDENTE e orientar avaliação médica externa]
    F --> G[Registrar pergunta e resposta]
    G --> B
    E --> I[Entregar resultado aos demais agentes]
```

Regras do processamento:

- Não presumir respostas; preservar a declaração original e registrar cada pergunta e
  resposta sem sobrescrever o histórico.
- O LLM pode sugerir perguntas, mas elas devem buscar dados que a pessoa possa informar.
  Não pedir que a pessoa faça um diagnóstico ou decida se uma condição clínica é segura.
- Revalidar o cadastro completo e reavaliar as regras após cada resposta. Uma resposta pode
  esclarecer um dado, mas não confirma diagnóstico nem remove sozinha um alerta clínico.
- Cada impedimento deve registrar seu tipo e estado (`ABERTA` ou `RESOLVIDA`). Ter uma resposta
  registrada não resolve automaticamente o impedimento; por exemplo, “não sei” pode manter a
  pendência aberta. Consultas ao RAG e análises de segurança também podem ser impedimentos sem
  uma pergunta ao usuário. Tipos previstos: `ESCLARECIMENTO_USUARIO`, `ANALISE_SEGURANCA`,
  `CONSULTA_RAG` e `AVALIACAO_EXTERNA`.
- Limitar o fluxo a **três rodadas de esclarecimento**. Uma rodada é um lote de perguntas
  enviadas e a resposta correspondente.
- Se a pessoa não souber responder, não responder após o limite ou a incerteza clínica
  permanecer, manter `PENDENTE`, não gerar o plano automático e orientar avaliação com
  profissional de saúde fora do app.
- Esse encaminhamento é uma orientação para atendimento externo, não uma fila de revisão
  humana dentro do produto. A primeira versão não terá um profissional revisando o caso no
  app.

## 8. Saída do Guardião

A saída será um objeto estruturado para consumo interno. Esta proposta descreve a semântica
dos campos, não o schema final. “Perfil validado” significa validado quanto à estrutura e
normalização; não significa diagnóstico ou informação clínica confirmada.

| Campo                    | Conteúdo e semântica                                                                                                                                                                                                  |
| ------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `perfil_validado`        | Cadastro validado e organizado, preservando as declarações originais junto às interpretações normalizadas. O dado enviado a cada agente deve ser limitado ao necessário para sua função.                              |
| `restricoes`             | Restrições rígidas consolidadas e aplicáveis pelo código/Planejador. Cada item deve indicar sua origem e referência verificável.                                                                                      |
| `ingredientes_excluidos` | Identificadores canônicos do ingrediente alergênico declarado e dos derivados confirmados. Cada exclusão deve indicar se veio da declaração direta ou de uma relação verificada, com a fonte/versão correspondente.   |
| `orientacoes_seguranca`  | Cuidados e recomendações informativas fundamentados, com referência às fontes disponíveis. Resultado do RAG pode apoiar este campo, mas não cria sozinho uma restrição rígida.                                        |
| `alertas`                | Riscos, incertezas, conflitos ou limitações relevantes, com impacto no fluxo e referências disponíveis.                                                                                                               |
| `pendencias`             | Impedimentos que podem suspender o planejamento, com tipo e estado aberto/resolvido. Esclarecimentos ao usuário registram campo, pergunta, resposta e rodada; uma resposta não encerra automaticamente o impedimento. |
| `status_atendimento`     | Um dos quatro estados definidos na seção 6.                                                                                                                                                                           |
| `justificativa`          | Resumo da decisão, distinguindo política de produto, regras determinísticas e evidências clínicas. Deve apontar fontes quando disponíveis e não inventar fundamentação.                                               |

### Rastreabilidade e distribuição

- A origem pertence a cada restrição individual, não apenas ao resultado inteiro. Exemplos:
  declaração do usuário, regra determinística aprovada ou relação verificada de derivação.
- Fontes clínicas do RAG devem ser registradas como evidência de `orientacoes_seguranca` ou
  `alertas`. Separadamente, o status `ATENDE/NÃO ATENDE` de uma ficha é uma política aprovada
  de atendimento: quando a ficha corresponder, Python aplica esse status.
- Texto clínico recuperado pelo RAG não cria sozinho exclusões rígidas de ingredientes. Essas
  restrições dependem de uma declaração identificada, relação de ingredientes verificada ou
  regra/política aprovada.
- Alertas, orientações e restrições são categorias distintas. Um alerta ou aviso de
  contaminação cruzada não substitui uma exclusão aplicada pelo Planejador.
- A saída completa do Guardião não deve ser enviada indiscriminadamente a todos os agentes.
  Cada integração recebe somente os campos necessários; o Planejador recebe a projeção
  definida no [contrato Guardião–Planejador](contrato-guardiao-planejador.md).
- Em `PENDENTE` ou `NAO_PERMITIDO`, a saída registra o status e a ação necessária, mas não
  autoriza a geração do plano.

O formato exato, os tipos dos itens e as referências de origem/evidência ainda serão
definidos antes da integração.

## 9. Informações recebidas

O front-end enviará o cadastro ao backend sem interpretar previamente o significado das
respostas. O backend valida o formato e aplica as regras; não confia na validação feita
somente pelo cliente.

| Grupo                 | Campos do formulário                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| --------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Identificação         | Nome, pronome, data de nascimento e região.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| Dados físicos         | Altura de 100 a 250 cm, peso de 30 a 250 kg, sexo biológico e nível de atividade em slider de 1,40 a 2,40, com incremento de 0,01. O Guardião calcula e classifica o IMC; atende de peso normal até obesidade grau I. A interface mostra apenas os rótulos de atividade: sedentário (1,40–1,54), pouco ativo (1,55–1,69), ativo (1,70–1,99) e muito ativo (2,00–2,40).                                                                                                                                                                                                        |
| Estilo alimentar      | Onívora, semivegetariana, ovolactovegetariana, lactovegetariana, vegana, pescetariana ou mediterrânea.                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| Alergias              | Ovo, leite (APLV), amendoim, soja, peixes, crustáceos, gergelim, trigo, centeio, cevada, aveia, amêndoa, avelã, castanha-de-caju, castanha-do-Brasil, macadâmia, noz, pecã, pistache e pinoli; mais “outra alergia” em texto livre.                                                                                                                                                                                                                                                                                                                                           |
| Intolerâncias         | Lactose, glúten, frutose, sacarose, frutos do mar, corantes alimentícios e carne de porco; mais “outra intolerância” em texto livre.                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| Condições de saúde    | Doença celíaca, diabetes tipo 2/pré-diabetes, diabetes tipo 1, diabetes gestacional, hipertensão, dislipidemia, doença renal crônica, cálculo renal, refluxo (DRGE), síndrome do intestino irritável (SII), doença de Crohn, retocolite ulcerativa, diverticulose sem crise, diverticulite aguda, pancreatite, esteatose hepática, cirrose, anemia ferropriva, fenilcetonúria, fibrose cística, transtorno alimentar, disfagia, pós-bariátrica, insuficiência cardíaca e gota/ácido úrico alto; mais “outra condição de saúde diagnosticada por profissional” em texto livre. |
| Preferências e rotina | Refeições realizadas — mínimo de três entre café da manhã, lanche da manhã, almoço, lanche da tarde, jantar e ceia — e alimentos de que não gosta, em texto livre separado por vírgulas.                                                                                                                                                                                                                                                                                                                                                                                      |

### Observações e pendências da entrada

- Nome e pronome servem à interação com a pessoa, não à decisão alimentar. Consultas ao RAG
  ou ao LLM devem usar somente os dados estritamente necessários.
- Altura será recebida em centímetros, limitada a 100–250 cm, e peso em quilogramas, limitado
  a 30–250 kg, alinhados aos campos `altura_cm` e `peso_kg` do Planejador. Data de
  nascimento, dados físicos e sexo biológico são dados sensíveis; ainda faltam regras de
  obrigatoriedade e limites para outros campos.
- O IMC é calculado como peso em kg dividido pela altura em metros ao quadrado. Para adultos,
  IMC abaixo de 18,5 ou a partir de 35,0 resulta em `NAO_PERMITIDO`; de 18,5 até abaixo de
  35,0 (peso normal, sobrepeso e obesidade grau I) pode ser atendido. A classificação é uma
  regra de elegibilidade do produto, não um diagnóstico clínico.
- Altura ou peso fora dos intervalos cadastrados gera erro de validação e solicitação de
  correção. Medidas válidas cujo IMC esteja fora da faixa atendida retornam `NAO_PERMITIDO`
  com o IMC e a classificação no resultado.
- A idade mínima de atendimento é 18 anos completos, calculada a partir da data de nascimento
  no momento da análise. A decisão é que o Planejador deve aceitar essa idade; o código
  consultado neste workspace ainda rejeita perfis abaixo de 19 e precisa receber a atualização
  combinada antes da integração.
- O slider de atividade deve usar o PAL numérico contínuo, sem exibir o número à pessoa. A
  granularidade escolhida é 0,01; a adaptação e a metodologia necessária no Planejador ainda
  precisam ser validadas.
- O rótulo da primeira faixa na interface será “sedentário”; o código atual do Planejador
  chama a categoria interna correspondente de `inativo`.
- O cadastro exige a seleção de pelo menos três refeições por dia.
- As condições são declaradas como previamente diagnosticadas; o Guardião não deve
  diagnosticar uma condição.
- O texto de “outra condição” será analisado pelo LLM para sugerir a identificação da
  condição, localizar sua ficha no RAG e sinalizar exigências potencialmente fora do escopo.
  O modelo não confirma o diagnóstico nem define o status de atendimento.
- Não encontrar uma ficha não significa, por si só, “ATENDE” nem “NÃO ATENDE”. A condição
  passa por uma triagem do LLM para identificar possíveis necessidades especializadas,
  estágios clínicos, monitoramento ou incompatibilidades com o escopo do plano-base.
- Se a triagem apontar um risco que exija cuidado especializado, ou não conseguir avaliar a
  condição com segurança, o plano automático é interrompido e a pessoa é orientada a
  procurar seu profissional de saúde.
- Se não houver um alerta que impeça o plano-base, o Guardião pode prosseguir com a
  alimentação geral prevista pelo produto, sem alegar que ela trata ou controla a condição.
  A saída estruturada deve registrar essa triagem para os outros agentes. Para a pessoa, deve
  retornar somente o aviso mínimo de que o plano é geral e não trata a condição.
- Nesta etapa, não retornar orientação educativa geral sobre a condição, como listas de
  alimentos aliados ou gatilhos. Fontes da Nutripédia apoiam a avaliação interna e a
  justificativa de alertas; não autorizam recomendações clínicas sem validação.
- “Outra alergia” e “outra intolerância” também são texto livre; seu fluxo de normalização e
  mapeamento ainda precisa ser especificado. Texto livre não equivale a validação diagnóstica.
- O mínimo de três refeições é uma regra do formulário confirmada; deve ser separado da
  decisão clínica de segurança.
- A distinção entre APLV e intolerância à lactose deve ser preservada no contrato. Uma não
  pode ser convertida automaticamente na outra.
- As faixas do slider PAL foram definidas, mas a metodologia para aplicar o valor contínuo
  ainda precisa ser validada com o Planejador.

## 10. Arquitetura e responsabilidades

### Python — validação, política e fluxo

- Validar a estrutura, os tipos, os campos obrigatórios, os enums e os intervalos do cadastro.
- Preservar as declarações originais do usuário junto às interpretações normalizadas.
- Aplicar a política de atendimento aprovada registrada na ficha e consolidar restrições em
  formato estruturado para os outros agentes.
- Validar e limitar as saídas do LLM/RAG; texto gerado não altera diretamente a política.
- Controlar o estado do processamento, as perguntas pendentes e as atualizações do cadastro.
  Isso não torna o Guardião dono do cadastro original do usuário.

### LLM + RAG — interpretação e sinalização

- Interpretar condições, alergias, intolerâncias e texto livre, sugerindo correspondências a
  IDs e fichas.
- Consultar a Nutripédia para fundamentar análises e preservar referências às fontes quando
  elas forem relevantes.
- Sinalizar riscos potenciais não cobertos e informações insuficientes; pode pausar a geração
  do plano e propor uma pergunta de esclarecimento.
- Não presumir diagnóstico, não inventar evidências e não tratar ausência de resultado no RAG
  como prova de ausência de risco.

### Ingredientes, derivados e contaminação cruzada

- A LLM pode apontar possíveis ingredientes compostos, derivados ou riscos para investigação,
  mas não é a autoridade final para liberar um ingrediente.
- A validação de ingredientes deve usar metadados confiáveis de composição e alergênicos,
  com regras em código. Se os metadados necessários estiverem ausentes, o ingrediente não é
  liberado.
- Sempre que uma alergia for relatada, o Guardião retorna um alerta padrão sobre risco de
  contaminação cruzada, mesmo que o mapeamento ainda não tenha sido confirmado ou que o plano
  automático seja interrompido. O alerta é separado das regras de intolerância.
- As fichas do RAG podem complementar o alerta com exemplos documentados de locais e etapas
  onde pode ocorrer contato cruzado. Esses exemplos devem manter as fontes e ser apresentados
  como ilustrativos, não como lista completa.
- A ausência de um exemplo na ficha ou de informação sobre um alimento específico não
  garante ausência de contaminação cruzada; o sistema deve comunicar essa limitação.

### Política de atendimento

- A política de produto é separada das evidências clínicas. A ficha pode carregar ambas, mas
  deve identificá-las separadamente.
- O status de atendimento da ficha é uma decisão aprovada do produto; Python o aplica.
- Exemplo registrado pela equipe: doença de Crohn está fora do escopo de atendimento por
  política do produto. Essa regra não deve ser inferida pelo LLM a cada execução.
- A política para alergias permite atendimento somente quando as restrições aplicáveis
  puderem ser validadas; isso não equivale a uma garantia contra contaminação cruzada.

## 11. Tratamento de alergias

- Uma alergia relatada em texto livre pode ser tratada como restrição preventiva mesmo sem
  uma ficha específica no RAG, desde que o ingrediente possa ser identificado.
- A LLM sugere a normalização do texto para um ingrediente com ID canônico. Se a identidade
  for ambígua, deve pedir esclarecimento; não deve inventar um ingrediente ou uma relação.
  Se a identidade continuar sem resolução, o plano automático não é gerado.
- Toda alergia passa por uma busca obrigatória de nomes conhecidos, sinônimos e variantes
  regionais antes de formar as exclusões. A região do usuário ajuda a ordenar e esclarecer
  candidatos, mas não limita a busca a nomes daquela região: o cadastro de alimentos pode
  usar termos de outros lugares.
- Sinônimos que apontam para o mesmo ingrediente são normalizados para a mesma identidade.
  Variantes ou alimentos relacionados não são tratados como sinônimos sem confirmação da
  fonte de dados. Se houver mais de uma interpretação plausível, o Guardião pede esclarecimento
  antes de gerar o plano.
- Uma base estruturada e versionada determina quais derivados conhecidos estão relacionados
  ao ingrediente principal. O ingrediente principal e esses derivados formam a lista de
  exclusões preventivas.
- Sinônimos e derivados são relações distintas: sinônimos resolvem nomes para a mesma
  identidade; derivados são identidades adicionais que entram na lista de exclusões conforme
  a base estruturada.
- A base precisa distinguir “relação consultada, sem derivados registrados” de “ingrediente
  ainda não mapeado”. Ausência de registro não prova ausência de derivados. Se a cobertura for
  desconhecida, o Guardião pede esclarecimento quando isso puder resolver a identidade; sem
  resolução suficiente, não gera o plano automático.
- A LLM pode consultar o RAG para encontrar fontes menos evidentes de atenção, ingredientes
  compostos e cuidados de preparo. Esses achados ficam separados das relações verificadas de
  derivação: não se tornam automaticamente uma nova exclusão permanente.
- Ingredientes compostos só podem ser validados com dados confiáveis de composição. Se os
  metadados não permitirem verificar a presença dos itens excluídos, o item alimentar não é
  liberado.
- Toda alergia relatada gera o aviso de contaminação cruzada definido acima. Exemplos
  recuperados do RAG complementam o aviso, sem serem tratados como exaustivos.
- As exclusões precisam chegar ao Montador como identificadores estruturados verificáveis,
  nunca apenas como texto em `avisos`. O contrato atual do Planejador usa IDs de restrições
  predefinidos e precisa ser ampliado ou adaptado para exclusões dinâmicas por ingrediente.
- Alergia à proteína do leite (APLV) não pode ser reduzida a intolerância à lactose; são
  exclusões distintas e precisam de representação correta no contrato do Planejador.

## 12. Pontos ainda a definir

- Campos e validações do cadastro de entrada.
- Critérios exatos de bloqueio e encaminhamento, além de validação profissional das regras.
- Validação profissional das regras determinísticas de condições fora do escopo, incluindo
  as classificações preliminares do protótipo para doença de Crohn e diabetes tipo 1.
- Contrato de entrada/saída para perguntas, respostas, rodada atual e motivo da pendência.
- Como retomar e reavaliar um caso `PENDENTE` quando houver novas informações.
- Schema final da saída, tipos dos itens e referências de origem/evidência.
- Sincronizar no workspace a atualização do Planejador para aceitar 18 anos; o código local
  consultado ainda rejeita idades abaixo de 19.
- Granularidade do slider e metodologia validada para aplicar o PAL contínuo, pois o contrato
  e os cálculos atuais do Planejador usam categorias.
- Fontes clínicas aprovadas, responsáveis pela revisão e versionamento das regras.
- Identificador técnico e disponibilidade via API do modelo informado, além dos limites de
  dados enviados ao provedor.
- Obrigatoriedade e limites dos demais campos do cadastro.
- Identificadores canônicos e fonte/versionamento da base estruturada de ingredientes e
  derivados conhecidos.
- Contrato para encaminhar exclusões por ingrediente ao Planejador, que hoje aceita apenas
  IDs de restrições predefinidos.

## Próxima etapa

Alinhar com `packages/recommendation` um contrato estruturado para exclusões por ingrediente
e derivados verificados. Em seguida, fechar a fonte, o versionamento e a cobertura da tabela
de relações, além dos tipos, unidades e limites dos campos do cadastro.

A revisão detalhada do contrato está em
[`contrato-guardiao-planejador.md`](contrato-guardiao-planejador.md).
