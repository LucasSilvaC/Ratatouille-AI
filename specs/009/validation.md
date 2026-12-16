# Validação da spec 009

Data: 2026-12-02. Critérios de aceitação verificados. Escopo: API Django,
comparada com HEAD e arquivos novos desta implementação. A alteração paralela
em `design/proposta.html` ficou fora da entrega.

## Ambiente

PostgreSQL 18 em contêiner descartável próprio, porta local 55439, base
`spec009`; testes Django em `test_spec009`. Não foi usada a configuração
operacional de `infra/.env`. RSA de 2048 bits gerada em memória, com somente
a chave pública configurada no processo HTTP.

Comandos executados com `apps/api/env/Scripts/python.exe` por runner temporário
em `infra/scripts/spec009-local.py`, configurando exclusivamente o alvo isolado:

```text
check
makemigrations --check --dry-run
spectacular --validate --fail-on-warn --file <arquivo temporário>
test apps.tests --noinput
migrate --noinput
seed_catalog
seed_catalog
runserver 127.0.0.1:18009 --noreload
```

Com ambiente de teste configurado, os mesmos argumentos podem ser passados
a `apps/api/manage.py`. Migração e seed exigem confirmar o alvo: nesta janela
foram aplicados somente à base descartável. Runner, script de smoke, servidor
e contêiner são removidos ao encerrar a validação. Não há scripts
`validate:changed`/`validate` no package.json; foi utilizada a validação real
do pacote Django. `compileall` verificou a sintaxe dos módulos alterados.

## Evidências T0–T4

| Verificação                              | Resultado                                                                                          |
| ---------------------------------------- | -------------------------------------------------------------------------------------------------- |
| Baseline antes de editar                 | 77 testes passaram                                                                                 |
| Ciclos HTTP red/green                    | seis tipos, contrato inválido, cadastro, contrato respondido e campos desconhecidos                |
| Leitura cifrada red/green                | JSON novo e texto legado sem reinterpretação                                                       |
| Gravação parcial red/green               | discriminador persistido com `update_fields`                                                       |
| Regressão completa                       | 96 testes passaram em 50,169 s                                                                     |
| Após ajuste final do mapeamento HTTP     | 18 testes de tipos e privacidade passaram                                                          |
| Check Django                             | sem problemas                                                                                      |
| Drift de migrações                       | nenhuma alteração detectada                                                                        |
| OpenAPI                                  | sem erros e sem avisos                                                                             |
| Upgrade `0006` → `0007`                  | ciphertext exato e perfil legado preservados; tipos inferidos                                      |
| Falha no segundo INSERT                  | HTTP 500 seguro e zero respostas gravadas                                                          |
| Seed em base nova                        | 18 perguntas e 217.810 objetos do fixture alimentar                                                |
| Seed repetido                            | zero perguntas criadas e catálogo preservado                                                       |
| Seed com catálogo existente/customização | UUID estável e texto personalizado preservados                                                     |
| Smoke HTTP real                          | JWT 200; anônimo 401; catálogo 200/18 perguntas; cadastro 201; combinação inválida 400; schema 200 |

O smoke também confirmou retorno somente de metadados, `no-store` e ausência
de gravação após erro. Os testes cobrem titular, outro usuário e staff,
histórico, perfil inalterado, oito campos obrigatórios, defaults de omissão,
limites e enums.

## Revisão

Segurança e arquitetura revisadas sequencialmente pelo agente principal,
sem alegação de revisão independente. Nenhum bloqueador no escopo implementado.

- Domínio depende somente da biblioteca padrão e de módulos de domínio.
  O caso de uso constrói o agregado e coordena a porta transacional; o
  adaptador ORM devolve metadados e os serializers adaptam HTTP.
- Todos os valores são validados antes da gravação. Falhas durante persistência
  também provocam rollback. Bloqueios das perguntas usam ordem estável e são
  compartilhados pela gravação individual e pela edição dos contratos.
- Contratos respondidos são protegidos, exclusão respeita a FK e não foi
  adicionada unicidade global que impeça histórico.
- Titularidade vem da autenticação; campos desconhecidos são rejeitados;
  conteúdo não aparece nas saídas. A auditoria usa evento e metadados seguros.
  A API permanece sem credencial de decifragem.
- Erros por campo e metadados de obrigatoriedade/unidades suportam o futuro
  formulário; não foi implementada interface nesta spec.

## Limites

Não houve migração operacional, acesso ao KMS real, implantação, validação
clínica nem integração com frontend/LLM/planejador. A suíte web não foi
executada, pois esse pacote não foi alterado. Não foi adicionada ferramenta
de lint Python: foram usados checks Django, compilação, testes e revisão.
Não há bloqueador pendente para o escopo da spec 009.
