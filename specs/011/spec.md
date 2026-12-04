# Integração do Montador LLM ao Planejador

Data: 2026-12-04. Escopo e decisões aprovados pelo usuário na conversa.

## Objetivo

Combinar as branches do Planejador e do Montador para oferecer interação por
linguagem natural, preservando a organização atual e as restrições determinísticas.

## Requisitos

- Aceitar pessoas a partir de 18 anos; aos 18, informar o uso de equações de adultos.
- Continuar recusando menores de 18 anos, gestantes e lactantes.
- Aceitar categoria de atividade ou PAL contínuo de 1,40 a 2,40.
- Usar Anjos por padrão quando PAL for informado, preservando seu valor exato.
  Sem PAL, manter EER 2023. EER explícito com PAL deve informar o enquadramento.
- Preservar escolhas, trocas, aprendizado e avisos do Guardião.
- A LLM escolhe ferramentas e explica resultados; alimentos, porções, metas e
  restrições continuam determinados e validados pelo Planejador.
- Preservar os consumidores existentes e testar os novos contratos.

## Limites

Sem integração ao web-app, migração de banco ou validação clínica. Não chamar
provedores pagos para validar o merge. Divergências adicionais de negócio devem
ser levadas ao usuário antes da implementação.
