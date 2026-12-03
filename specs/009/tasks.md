# Tarefas: cadastro alimentar e questionário tipado

Status: concluído e validado em ambiente isolado. Spec: [spec.md](spec.md).
Plano: [plan.md](plan.md).

## Arquivos e responsabilidades

- `apps/api/apps/diagnosis/catalog.py`: enums e perguntas padrão do cadastro.
- `apps/api/apps/models.py`: metadados das perguntas e formato das respostas.
- `apps/api/apps/diagnosis/serializers.py`: contratos de perguntas e respostas.
- `apps/api/apps/diagnosis/domain.py` e `registration.py`: objetos de valor,
  validação tipada, agregado e porta de repositório do envio completo.
- `apps/api/apps/diagnosis/application.py` e `repositories.py`: caso de uso e
  adaptador Django para gravação atômica e bloqueio de contratos.
- `apps/api/apps/diagnosis/views.py` e `schema.py`: apresentação HTTP e OpenAPI.
- `apps/api/apps/diagnosis/sealed_responses.py` e leitor interno existente:
  compatibilidade do formato cifrado com valores tipados, se necessário.
- `apps/api/apps/management/commands/seed_catalog.py` e comando de perguntas:
  inicialização idempotente independente do estado dos alimentos.
- `apps/api/apps/urls.py`: rota de cadastro completo.
- `apps/api/apps/migrations/0007_*`: evolução aditiva e backfill de metadados.
- `apps/api/apps/tests/test_questionnaire_types.py`: contratos tipados.
- `apps/api/apps/tests/test_cadastro.py`: fluxo completo, autorização e atomicidade.
- `apps/api/apps/tests/test_questionnaire_seed.py`: catálogo e idempotência.
- `apps/api/README.md`, `apps/api/apps/tests/README.md` e guia de migrações:
  uso e comandos efetivamente verificados.

## Execução

- [x] T01: Fixar contrato e aprovação; registrar baseline da suíte atual.
- [x] T02: Provar escolha múltipla por teste HTTP falhando; implementar metadados,
      enum e validação mínima; confirmar teste verde.
- [x] T03: Repetir ciclos red/green para número, data, booleano, escolha única e
      texto, incluindo limites, duplicatas e rejeição de tipos incorretos.
- [x] T04: Provar seed das 18 perguntas; implementar catálogo e seed idempotente;
      verificar execução em base vazia e com alimentos existentes.
- [x] T05: Provar envio completo via HTTP; implementar validação combinada,
      gravação atômica e retorno de metadados. Provar rollback em caso inválido.
- [x] T06: Gerar e revisar migração; verificar upgrade sem perda de dados legados
      e ausência de drift dos modelos.
- [x] T07: Revisar isolamento, criptografia, edição de perguntas respondidas e
      histórico; executar regressão completa da API e validação OpenAPI.
- [x] T08: Executar smoke HTTP real em ambiente isolado; documentar resultados e
      limitações; atualizar README e relatório final.

Regras: cada mudança de comportamento deve ter ciclo red/green observado.
Não executar migração em dados operacionais sem confirmação do alvo. Não
adicionar credencial de decifragem à API nem alterar arquivos do frontend.
