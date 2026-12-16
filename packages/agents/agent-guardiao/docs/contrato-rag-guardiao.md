> Referência histórica do commit `4cc7aaf`. O corpo e seus links descrevem a árvore de origem e podem contrariar S1. O comportamento vigente está no [README](../README.md) e na [matriz de migração](../../../../docs/migration-guardiao.md). Os bytes originais estão no arquivo histórico.

# Requisitos de integração: Guardião e Nutripédia

**Estado:** proposta para alinhamento com a pessoa responsável pelo RAG. Este documento
descreve o que o Guardião precisa consumir; não solicita mudanças específicas na
implementação da Nutripédia.

## Contexto

O Guardião será implementado em `packages/agents`. A Nutripédia/RAG é desenvolvida por outra
pessoa e poderá ser consultada por vários agentes. O Guardião não deve depender de detalhes
internos do índice, do modelo de embeddings ou do provedor de LLM.

As fichas pesquisadas de doenças, alergias e intolerâncias contêm uma classificação de
atendimento que representa uma política aprovada pelo produto. Essa política deve ser
distinta da evidência clínica que a fundamenta. Para o Guardião usar a informação com
segurança, a consulta precisa identificar a ficha correta e expor o status da política, sua
justificativa e as fontes clínicas de maneira estruturada ou inequivocamente parseável.

## O que o Guardião precisa consultar

1. **Ficha por identificador e categoria**, quando já houver um ID canônico para a condição,
   alergia ou intolerância.
2. **Busca por texto**, quando a pessoa informar um termo livre ou ainda não houver ID
   canônico, incluindo o campo “outra condição de saúde diagnosticada por profissional”.
3. **Evidências e explicação**, para que o Guardião avalie a classificação e justifique
   internamente decisões e alertas com as fontes correspondentes.
4. **Alertas adicionais**, caso a consulta identifique uma exigência ou risco que ainda não
   esteja representado nas regras conhecidas. Esses alertas podem pausar o plano automático;
   não alteram a classificação da ficha.
5. **Exemplos de contaminação cruzada** registrados na ficha, quando houver, com a fonte que
   os sustenta. Os exemplos complementam o aviso obrigatório do Guardião e não são exaustivos.
6. **Fontes adicionais de atenção para alergias**, como ingredientes compostos, nomes
   alternativos e cuidados de preparo, sempre separadas de uma relação confirmada de
   ingrediente principal e derivados.

## Resposta mínima esperada

O formato exato fica a critério da implementação do RAG. Como proposta, a resposta precisa
carregar os seguintes campos:

```json
{
  "resultado_consulta": "ENCONTRADA",
  "ficha": {
    "id": "condicao_exemplo",
    "categoria": "condicao",
    "politica_atendimento": "NAO_ATENDE",
    "justificativa": "Justificativa registrada na ficha.",
    "criterios_ou_requisitos": [],
    "restricoes": []
  },
  "alertas_adicionais": [],
  "fontes": [
    {
      "documento": "referencia",
      "pagina": 1,
      "trecho": "Trecho que sustenta a informação."
    }
  ],
  "versao_ficha": "versao-ou-identificador",
  "revisada_em": "AAAA-MM-DD"
}
```

O exemplo é ilustrativo; `condicao_exemplo` e o status não descrevem uma recomendação
clínica real. Os valores e significados permitidos para `categoria`, `politica_atendimento`
e `resultado_consulta` ainda precisam ser acordados.

## Regras de uso no Guardião

- O Guardião usa a `politica_atendimento` aprovada e registrada na ficha; não pede ao LLM
  que a deduza novamente a partir de texto livre.
- Evidências clínicas e política do produto devem permanecer identificáveis separadamente,
  mesmo que sejam apresentadas juntas na mesma ficha.
- Para uma condição informada em texto livre, o LLM pode sugerir a condição e o ID da ficha
  correspondente. Isso é identificação de texto, não diagnóstico. O Guardião só aplica o
  status após localizar uma ficha inequívoca. Sem ficha, aplica a política de condição não
  listada; se a correspondência for ambígua, pausa o plano automático.
- A classificação precisa manter vínculo com a ficha e suas fontes. Uma paráfrase do LLM,
  sem status e proveniência identificáveis, não é suficiente para decidir.
- A lógica do Guardião aplica o status e as restrições segundo regras explícitas e
  versionadas.
- Um alerta adicional do RAG/LLM pode interromper a geração do plano e criar uma pendência
  de segurança, mas não pode liberar um caso classificado como não atendido, remover
  restrições ou criar sozinho uma nova regra clínica.
- A inexistência de uma ficha de alergia no RAG não impede registrar como exclusão preventiva
  um ingrediente identificável declarado pela pessoa. O LLM pode normalizar o texto para um
  ID candidato; a identidade ambígua exige esclarecimento.
- A relação entre o ingrediente principal e seus derivados excluídos vem de uma base
  estruturada e versionada, não de uma inferência livre do LLM nem de uma fonte potencial
  recuperada pelo RAG.
- Fontes de atenção encontradas pelo RAG, como ingredientes compostos ou cuidados de preparo,
  devem ser retornadas separadamente das relações verificadas de derivação. Elas apoiam a
  avaliação e não viram automaticamente exclusões permanentes.
- Sempre que o cadastro relatar uma alergia, o Guardião devolve um aviso padrão de
  contaminação cruzada, mesmo sem mapeamento confirmado ou quando o plano for interrompido.
  Exemplos recuperados das fichas são adicionais e precisam manter a referência da fonte.
- A ausência de exemplos na ficha não significa que a contaminação cruzada esteja ausente ou
  que um alimento específico seja seguro.
- A confirmação da pessoa pode esclarecer um dado do cadastro, mas não substitui a validação
  clínica de uma ficha ou de um alerta.
- Consultas enviadas ao RAG devem conter apenas o contexto necessário, sem nome ou outros
  dados pessoais que não sejam relevantes para a busca.

## Comportamento em resultados incompletos

O Guardião precisa distinguir pelo menos estes resultados:

- **Ficha encontrada:** há uma ficha identificável e status disponível.
- **Não encontrada:** não há ficha correspondente; não presumir `ATENDE`.
- **Ambígua ou conflitante:** há mais de uma correspondência ou informações incompatíveis;
  pausar a geração do plano.
- **Incompleta:** falta status, justificativa ou proveniência necessária; pausar a geração.
- **Indisponível:** RAG não respondeu; não converter falha técnica em autorização.

Sem revisão profissional em tempo real no app, uma pendência de segurança não resolvida
impede o plano automático e orienta a pessoa a procurar seu profissional de saúde.

Uma ficha não encontrada não determina sozinha a elegibilidade. O Guardião aplica a política
de condição não listada: a LLM pode sinalizar uma necessidade fora do escopo e pausar o plano;
se não houver alerta impeditivo, pode ser oferecido somente o plano-base geral, sem alegar
tratar a condição. A pessoa recebe somente o aviso mínimo de que o plano é geral e não trata
a condição; não recebe orientação educativa sobre gatilhos ou alimentos aliados nessa etapa.
As evidências da Nutripédia apoiam a avaliação interna e a justificativa de alertas.

## Pontos para alinhar com a pessoa responsável pelo RAG

- Como identificar e consultar uma ficha por categoria e ID canônico?
- A classificação de atendimento é um campo recuperável diretamente ou está somente em
  texto livre?
- Quais são os valores possíveis de status e a definição de cada um?
- Como a resposta preserva fonte, página/trecho, versão e data de revisão?
- Como a consulta representa ficha ausente, ambiguidade, conflito, incompletude e falha?
- O RAG consegue devolver possíveis alertas adicionais separadamente da classificação da
  ficha?
- Qual interface de chamada estará disponível para os agentes Python?

## Limite de escopo

Este contrato não exige alterar o índice, os documentos ou o algoritmo de busca do RAG. Ele
define somente os dados que o Guardião precisa receber para aplicar suas próprias decisões
de forma rastreável e segura.

## Dependência do contrato com o Planejador

O fluxo de alergias também depende de o Planejador aceitar exclusões por IDs de ingredientes,
incluindo o ingrediente declarado e os derivados verificados. O contrato atual do Planejador
usa uma lista fechada de restrições e não aceita nomes arbitrários:

- [`entrada_planejador.schema.json`](../../recommendation/src/ratatouille_recommendation/dados/entrada_planejador.schema.json)
- [`restricoes.py`](../../recommendation/src/ratatouille_recommendation/restricoes.py)

Essa integração exige uma mudança coordenada em `packages/recommendation`. Texto livre em
`avisos` não substitui uma restrição que o Montador consiga aplicar.
