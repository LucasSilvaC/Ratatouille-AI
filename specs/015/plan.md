# Plano do porte

Objetivo aprovado pela solicitação: reproduzir as alterações da branch fonte
nos módulos existentes; execução sequencial, sem subagentes.

## Evidência e mapeamento

- Base inicial limpa; 236 testes passam, 30 testes de catálogo desmarcados.
- `dri.py` → `tools/regras_nutricionais/metas_dri.py`.
- `montador.py` → classificador, despensa, ajustador e montador existentes.
- `avaliador.py` → pontuador, seletor e avaliador existentes.
- `planejador.py` → `agent.py`, preservando `state.py` e `memory.py`.
- FastAPI/TypeScript antigos → contratos e conversa Python; transporte DRF atual.
- CSVs → `data/`; comparação → `scripts/comparar_saidas.py`.

## Janela de execução

1. TDD das metas e programação de refeições, depois porções, amostragem e ranking.
2. Portar dados versionados e testes de comportamento da origem, com imports e
   fixtures atuais; atualizar expectativas que descrevem comportamento substituído.
3. Sincronizar contratos JSON, prompt e consumidores Django de metas/catálogo.
4. Portar comparação com data determinística e leitura/escrita UTF-8 explícitas.
5. Atualizar documentação e validar diff, schemas (T0), comportamentos (T1),
   fronteiras Django/JSON (T2) e regressão integral do pacote (T3).

Não existe `validate:changed`/`validate` no package.json deste projeto. Usar os
comandos Python e Django dos README, com base `HEAD` e diff rastreável. Revisar
validação de entradas, restrições e ausência de segredos. Nenhuma migração de
dados operacional ou chamada paga ao provedor faz parte da validação.
