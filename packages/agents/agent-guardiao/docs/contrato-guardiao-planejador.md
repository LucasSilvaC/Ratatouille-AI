> Referência histórica do commit `4cc7aaf`. O corpo e seus links descrevem a árvore de origem e podem contrariar S1. O comportamento vigente está no [README](../README.md) e na [matriz de migração](../../../../docs/migration-guardiao.md). Os bytes originais estão no arquivo histórico.

# Contrato de integração: Guardião → Planejador

**Estado:** integracao experimental Guardiao -> Planejador na API. Mapeamentos deterministas cobrem escolhas conhecidas; regras citadas podem cobrir condicoes de saude com IDs suportados. Vetos manuais da matriz prevalecem. As demais secoes registram limitacoes e propostas futuras.

## Interface atual do Planejador

O Planejador recebe um objeto JSON por `Planejador.da_entrada(...)`. O schema está em
[`entrada_planejador.schema.json`](../../recommendation/src/ratatouille_recommendation/dados/entrada_planejador.schema.json).
`dados_dri` é obrigatório; os demais campos são opcionais.

- `dados_dri` exige `sexo`, `idade`, `altura_cm`, `peso_kg` e uma destas opções: `atividade`
  ou `pal`. Aceita idade a partir de 18 anos; abaixo de 18, gestação e amamentação são
  recusadas. Aos 18, a calculadora usa equações de adultos e devolve um aviso.
- `pal` aceita valores de `1,40` a `2,40` em passos de `0,01`. Com PAL, o método padrão é
  `anjos` e usa o valor contínuo. Se `metodo` for `eer2023`, o PAL é enquadrado numa categoria
  e essa aproximação aparece nos avisos.
- `atividade` aceita `inativo`, `sedentario`, `pouco_ativo`, `ativo` ou `muito_ativo`.
  Também é possível informar `metodo`, `gestante` e `amamentando` em `dados_dri`.
- `refeicoes` aceita as três refeições principais ou as cinco refeições suportadas pelo
  Montador. `refeicoes_por_dia` aceita `3` ou `5`; se os dois forem enviados, a lista define
  o cronograma. Combinações com `ceia` ou quatro refeições não são aceitas.
- `regiao` aceita Brasil e as cinco regiões; a integração deve validar esse enum antes do
  envio, em vez de depender do fallback interno para Brasil.
- `restricoes` aceita somente os IDs fechados definidos em
  [`restricoes.py`](../../recommendation/src/ratatouille_recommendation/restricoes.py).
  Um ID desconhecido é rejeitado; não deve ser enviado texto livre.
  `sem_ovo` representa exclusão por escolha alimentar; `alergia_ovo` representa alergia.
- `nao_misturar` aceita pares de tipos conhecidos pelo Avaliador. `nao_gosta` aceita termos
  para comparação com nomes de alimentos; não substitui uma restrição de segurança.
- `avisos` são devolvidos ao consumidor, mas não são usados para filtrar alimentos. Portanto,
  aviso não substitui restrição.
- As restrições reconhecidas são aplicadas deterministicamente na montagem, na avaliação e
  nas substituições. Se não houver opção segura, o Planejador retorna
  `sem_opcoes_seguras: true` e uma lista `opcoes` vazia; não relaxa restrições para completar
  o cardápio.

Referências atuais:

- [`entrada_planejador.schema.json`](../../recommendation/src/ratatouille_recommendation/dados/entrada_planejador.schema.json)
- [`Planejador.da_entrada`](../../recommendation/src/ratatouille_recommendation/planejador.py)
- [`restricoes.py`](../../recommendation/src/ratatouille_recommendation/restricoes.py)
- [`test_entrada.py`](../../recommendation/tests/test_entrada.py)
- [`test_contrato_guardiao.py`](../../recommendation/tests/test_contrato_guardiao.py)

Os testes de entrada e de contrato validam o schema, exemplos de entrada, PAL, idade,
restrições fechadas e resultados sem opções seguras.

## Estado da integração com o Guardião

O formato de entrada do Planejador pode ser testado diretamente com Planejador.da_entrada(...). A ponte HTTP tambem aceita ResultadoGuardiao; projecoes podem vir de decisao manual, mapeamento determinista de escolha explicita ou regra operacional ligada a fonte citada.

Para editar os mapeamentos e decisões, use a
[`matriz_politicas_guardiao.csv`](../evals/guardiao/matriz_politicas_guardiao.csv). Ela guarda
as propostas e as decisões manuais; o runtime lê somente os campos de aprovação manual. A LLM
pode preencher sugestões de política e IDs, mas não pode aprová-las nem ativá-las diretamente.
As expectativas manuais anteriores ficam registradas separadamente e não são políticas ativas.

Para testar o Planejador sem o Guardião, use os exemplos válidos do schema e
`test_contrato_guardiao.py`. Isso continua sendo um teste isolado, diferente da rota integrada.

### Ponte HTTP disponível

A API de IA agora oferece `POST /montador/sessoes/guardiao`, que recebe um
`ResultadoGuardiao` e cria uma sessão somente se o status for `PERMITIDO` ou `COM_CUIDADOS`.
Ela converte PAL, sexo, idade, regiao, refeicoes, avisos e restricoes. Para condicoes de saude, aceita regra operacional do Guardiao se citar trecho recuperado, sugerir ATENDE e usar IDs do Planejador. A matriz fornece politicas manuais e NAO_ATENDE sempre veta. IDs desconhecidos, falta de fonte, extracao inconclusiva ou regra sem restricao executavel nao liberam sessao. RAG e extrator recebem apenas categoria, declaracao e trechos, sem dados de identificacao.

O runtime le decisoes manuais da matriz. A API tambem aplica mapeamentos deterministas de formulario e regras operacionais citadas, desde que os IDs sejam aceitos pelo Planejador. A LLM nao pode emitir IDs fora dessa lista. Um veto NAO_ATENDE prevalece sobre qualquer mapeamento ou regra extraida.
A versao atual da matriz tem 66 declaracoes manualmente aprovadas: 43 ATENDE e 23 NAO_ATENDE. INCONCLUSIVO sem regra operacional citada e validavel mantem o caso pendente; escolhas explicitas com mapeamento fechado continuam aplicaveis. Tres declaracoes sem ID deterministico (Outra texto livre para alergia e intolerancia, e Corantes alimenticios) continuam sem regra e falham fechado.
A matriz não contém declarações pendentes de revisão manual, mas a aprovação não amplia as
capacidades do Planejador. A rota
`POST /montador/sessoes` continua disponível para testes isolados com entrada manual e não
passa pelo Guardião.

Esta ponte integra os pacotes Python por meio de `apps/ai-api`; não integra o web-app, que
continua sem conexão com esses pacotes.

## Dados alimentares já disponíveis

O pacote `packages/recommendation` já inclui:

- `tbca_som.csv`, com códigos e descrições da TBCA, dados nutricionais e colunas para
  alérgenos/dietas.
- `despensa.csv`, usado pelo Montador, que reúne códigos e descrições dos alimentos com
  frequência, porção típica, refeição, grupo e região derivados do processamento da POF
  2017–2018, além das camadas `nucleo` e `diversidade`.

Portanto, há dados do Planejador que podem ser reaproveitados; não é necessário colocá-los
no RAG para filtrar refeições. A POF ajuda a ordenar alimentos e porções por região, mas não
é, por si só, uma base validada de sinônimos nem de segurança alérgica.

Os campos `codigo`, `descricao` e `id_base`, e as colunas atuais de alérgenos, são úteis como
fonte para construir o mapeamento. Ainda não equivalem a um catálogo completo de ingredientes
canônicos: descrições com aliases e regras por palavras não garantem cobertura nem composição
de todos os alimentos compostos.

Como proposta, criar um mapeamento estruturado e versionado que relacione:

- identidade canônica do ingrediente e seus nomes/aliases verificados, incluindo região e
  fonte quando aplicável;
- códigos `codigo` da TBCA e registros da despensa que correspondem a cada identidade;
- ingredientes e derivados confirmados, sem confundir sinônimos com derivados;
- composição conhecida dos alimentos compostos, distinguindo composição verificada de dados
  ausentes.

A POF pode ajudar a priorizar pesquisa de termos usados em diferentes regiões. A confirmação
de que dois nomes são sinônimos e a relação entre um ingrediente e seus derivados precisam de
fontes apropriadas e não devem ser inferidas apenas por frequência regional ou similaridade
de texto. Até que o Planejador aplique esse mapeamento de forma determinística em montagem e
substituições, os aliases não devem ser tratados como filtro de segurança garantido.

## Responsabilidades na integração

### Guardião

- Validar o cadastro e interpretar as declarações do usuário antes de chamar o Planejador.
- Aplicar a política de atendimento e decidir se o fluxo pode prosseguir.
- Enviar apenas informações normalizadas e restrições que possam ser verificadas pelo
  Planejador.
- Manter os avisos e as explicações separados das regras que efetivamente bloqueiam
  alimentos.

### Planejador

- Não interpretar texto livre nem decidir se uma condição clínica é atendida pelo produto.
- Receber IDs validados, aplicar suas restrições deterministicamente e devolver resultados
  explícitos.
- Reaplicar as mesmas restrições ao gerar opções e ao sugerir ou executar substituições.

## Extensão necessária para alergias livres

A política atual usa um vocabulário fechado de restrições. Isso não representa diretamente
uma alergia a qualquer ingrediente identificável, como mostarda, nem os IDs de seus derivados
verificados.

Como proposta a validar com `packages/recommendation`, o contrato deve aceitar uma coleção
estruturada, por exemplo `ingredientes_excluidos`, contendo identificadores do ingrediente
principal e dos derivados confirmados por uma base versionada:

```json
{
  "ingredientes_excluidos": [
    "ingrediente:mostarda",
    "ingrediente:id_do_derivado"
  ]
}
```

Esses identificadores poderiam ser chaves legíveis, como `ingrediente:mostarda`; não precisam
ser números ou UUIDs, nem são algo que o usuário tenha de informar. O importante é que cada
chave tenha um significado único e estável no catálogo. O nome do campo e o formato são
ilustrativos; ainda precisam ser acordados com o catálogo e o Planejador.

O texto original informado pela pessoa deve continuar preservado no registro do Guardião.
Para o Planejador, o Guardião envia a representação normalizada e resolvida no catálogo. A
LLM pode sugerir a normalização, mas o sistema precisa confirmar que ela corresponde a uma
entrada conhecida; se houver ambiguidade, pede esclarecimento. Não usar o texto livre original
como única regra de bloqueio nem colocar as exclusões somente em `avisos`.

## Resolução de sinônimos e nomes regionais

Toda alergia deve passar por uma busca de alias antes de chamar o Planejador. Por exemplo,
`mandioca`, `macaxeira` e `aipim` podem ser cadastrados como nomes que resolvem para o mesmo
ingrediente canônico. A lista de aliases deve vir de uma fonte estruturada e revisável, não
ser criada livremente pela LLM.

A região informada ajuda a priorizar candidatos e a formular uma pergunta quando o nome for
ambíguo, mas a busca também considera nomes usados em outras regiões. A pessoa não precisa
confirmar cada sinônimo quando a resolução for única e confiável; deve esclarecer quando
houver mais de uma interpretação plausível.

Esse mesmo mapeamento precisa existir no lado do catálogo alimentar: nomes e ingredientes de
pratos compostos devem resolver para as mesmas identidades canônicas usadas nas exclusões.
Buscar aliases somente no texto informado pela pessoa não garante que o Planejador encontre
o ingrediente em suas opções.

## Validações exigidas no Planejador

- Confirmar que cada ID recebido existe no catálogo e corresponde ao ingrediente esperado.
- Excluir qualquer candidato que contenha diretamente um ID proibido ou um derivado
  confirmado.
- Validar a composição completa de ingredientes compostos quando ela estiver disponível.
- Reaplicar as exclusões na montagem, na avaliação final e nas substituições.
- Não ignorar silenciosamente IDs desconhecidos nem tratar metadados ausentes como prova de
  ausência do alergênico.
- Se não houver opções que satisfaçam todas as restrições de segurança, devolver um resultado
  explícito sem relaxar essas restrições.

As fontes menos evidentes encontradas pelo RAG, os cuidados de preparo e o aviso de
contaminação cruzada permanecem informações de atenção. Não se convertem automaticamente em
exclusões permanentes. A contaminação cruzada não pode ser garantida pelo Planejador.

## Quando chamar o Planejador

- Política de atendimento bloqueada, risco ainda pendente ou identidade de alergênico não
  resolvida: não chamar o Planejador.
- Condição não listada sem alerta impeditivo: pode chamar para gerar apenas o plano-base
  geral, sem personalização ou alegação de tratamento da condição.
- Alergia identificada: chamar somente quando as exclusões necessárias forem representáveis
  e aplicáveis; devolver também o aviso obrigatório de contaminação cruzada.

## Pontos a decidir antes da implementação

- Usar IDs do catálogo atual, novos IDs canônicos de ingredientes ou uma relação explícita
  entre ambos.
- Manter as restrições categóricas atuais em paralelo com exclusões por ingrediente, ou
  migrar alergias existentes para o novo formato.
- Como o catálogo registra ingredientes compostos, derivados, fontes de alergênicos e
  cobertura/ausência de metadados.
- Qual erro/resultado o Planejador devolve para IDs desconhecidos e para ausência de opções
  seguras.
- Como versionar a política do Guardião, a tabela de derivados e o contrato entre pacotes.
