# Contrato de integração: Guardião → Planejador

**Estado:** rascunho de revisão. A seção “interface atual” descreve o código existente; as
demais seções registram requisitos e propostas ainda não implementados.

## Interface atual do Planejador

O Planejador recebe um objeto JSON por `Planejador.da_entrada(...)`. O schema atual permite
`nome`, `dados_dri`, `regiao`, `restricoes`, `nao_misturar`, `nao_gosta` e `avisos`; somente
`dados_dri` é obrigatório.

- `restricoes` aceita somente os IDs fixos definidos em `restricoes.py`. Um ID desconhecido
  é rejeitado; não deve ser enviado como texto livre.
- `avisos` são devolvidos ao consumidor, mas não são usados para filtrar alimentos. Portanto,
  aviso não substitui restrição.
- As regras conhecidas são aplicadas deterministicamente pelo Planejador antes e depois da
  montagem; as substituições também reutilizam as restrições existentes.
- `dados_dri.atividade` recebe atualmente uma categoria textual (`inativo`, `pouco_ativo`,
  `ativo` ou `muito_ativo`), não um PAL numérico contínuo. O método EER usa coeficientes por
  categoria; o método Anjos usa valores NAF fixos por categoria.
- A decisão para o Guardião é receber um PAL contínuo de `1,40` a `2,40`, enquanto a interface
  mostra somente a categoria correspondente. O incremento escolhido é `0,01`. Isso exige
  alterar o contrato e os cálculos do Planejador; o valor não pode ser reduzido silenciosamente
  a uma categoria se deve afetar o resultado.
- O campo numérico do contrato e a metodologia de cálculo compatível com PAL contínuo ainda
  precisam ser definidos e validados antes de integrar.
- A calculadora atual rejeita idade inferior a 19 anos. A decisão de entrada do Guardião
  é aceitar a partir de 18 anos completos, e o Planejador deverá ser atualizado para isso. O
  código consultado neste workspace ainda rejeita idades abaixo de 19; sincronizar a atualização
  antes da integração e não tratar o limite atual como a decisão final do produto.

Referências atuais:

- [`entrada_planejador.schema.json`](../../recommendation/src/ratatouille_recommendation/dados/entrada_planejador.schema.json)
- [`Planejador.da_entrada`](../../recommendation/src/ratatouille_recommendation/planejador.py)
- [`restricoes.py`](../../recommendation/src/ratatouille_recommendation/restricoes.py)
- [`test_entrada.py`](../../recommendation/tests/test_entrada.py)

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
