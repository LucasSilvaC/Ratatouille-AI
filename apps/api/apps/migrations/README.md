# Migrações do banco

## Cadastro alimentar tipado (`0007`)

A migração adiciona metadados a `Pergunta` e o discriminador `formato` a
`Resposta`. Perguntas anteriores recebem `texto` quando habilitavam texto livre
e `escolha_unica` nos demais casos. O backfill não lê, decifra ou regrava
ciphertext, não altera o perfil e não adiciona unicidade usuário/pergunta.

Após migrar, rode `seed_questionnaire` ou `seed_catalog`. Os códigos
`cadastro.<campo>.v1` e UUIDs determinísticos permitem repetir a carga sem
duplicação ou sobrescrita de customizações. Uma pergunta respondida exige nova
versão/código para mudar tipo, opções, unidade ou limites.

O teste `test_questionnaire_migration` verifica o upgrade `0006` → `0007` em
PostgreSQL descartável. Antes de aplicar em ambiente operacional, confirme o
alvo e siga a política de backup desse ambiente. A validação da spec 009 usa
exclusivamente banco isolado; não representa migração operacional aplicada.

## Operação

Uma migração é um arquivo Python que registra como o esquema ou os dados mudam entre versões. O Django usa as dependências declaradas em cada arquivo para escolher a ordem e registra o que foi aplicado na tabela `django_migrations`.

As migrações da API definem o esquema PostgreSQL administrado pelo ORM do Django.
Ao mudar um modelo, rode `makemigrations api` e revise o arquivo gerado. Para uma
migração que altera dados existentes, valide primeiro em um banco isolado com dados
representativos. A carga inicial do catálogo é executada com `seed_catalog` depois
de `migrate`. Consulte o [guia do banco](../../../../infra/database/README.md).

Comandos a partir da raiz do repositório, usando o ambiente descrito no [guia da API](../../README.md).

```powershell
node infra/scripts/with-env.mjs apps/api/env/Scripts/python.exe apps/api/manage.py showmigrations api
node infra/scripts/with-env.mjs apps/api/env/Scripts/python.exe apps/api/manage.py makemigrations --check --dry-run
node infra/scripts/with-env.mjs apps/api/env/Scripts/python.exe apps/api/manage.py migrate --plan
```

`showmigrations` mostra o histórico aplicado. `makemigrations --check --dry-run` verifica se o modelo exige uma migração nova sem gravar arquivos. `migrate --plan` mostra o que seria aplicado ao banco configurado.
