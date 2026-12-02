# Routing: cadastro alimentar e questionário tipado

Data: 2026-12-02. Host: Codex. Complexidade: DEEP/HIGH. SDD: full.

## Escopo refinado

Adaptar exclusivamente a API Django para receber todos os campos pessoais e
alimentares dos HTMLs, com enums, tipos e validações coerentes; gerar migração,
popular perguntas por padrão e provar funcionamento HTTP antes do frontend.

## Rota

Auditoria do código e dos protótipos → spec → plano → aprovação do novo contrato
e da estratégia de migração → execução sequencial → TDD → revisão e testes.

## Skills e políticas

Refinamento de pedido, grill-with-docs somente para decisões bloqueantes,
route-feature, feature-delivery-workflow, TDD, políticas de segurança e revisão
de segurança/arquitetura nos limites de persistência e entrada da API.

## Orquestração atual

O pedido atual autoriza a implementação, sem solicitar subagentes. Esta janela
executa auditoria, TDD, implementação e revisão sequencialmente no agente
principal. Referências anteriores a delegação não são tomadas como nova
autorização do usuário.

## Gates

- Antes de implementar: contrato concreto revisável e aprovação humana das
  decisões de persistência e contrato público exigida pelo Acrux.
- Depois: checks Django, migração, contrato HTTP, regressão do pacote e smoke
  local; revisão de privacidade, acesso e compatibilidade.
