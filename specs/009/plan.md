# Plano: cadastro alimentar e questionário tipado

Status: executado e validado em ambiente isolado em 2026-12-02. Veja [validação](validation.md). Spec: [spec.md](spec.md).

## Contrato proposto

Manter `/api/perguntas/` e `/api/respostas/` e acrescentar
`POST /api/cadastro/` para o envio completo autenticado e atômico.

`Pergunta` recebe `codigo` único opcional para legados, `tipo` enum,
`grupo`, `ordem`, `obrigatoria`, `unidade`, limites explícitos de texto,
número, precisão e quantidade de escolhas. Tipos: `texto`, `numero`, `data`,
`booleano`, `escolha_unica`, `escolha_multipla`.

Opções novas separam `valor` de `rotulo`. Perguntas antigas com strings
continuam aceitas. A validação aceita apenas a forma correspondente ao tipo;
o catálogo comporta as 25 condições sem o limite anterior de 20 opções.
Não usar uma linguagem arbitrária de regras dentro de JSON.

Exemplo de pergunta nova:

```json
{
  "codigo": "cadastro.regiao.v1",
  "pergunta": "Qual é a sua região?",
  "tipo": "escolha_unica",
  "grupo": "cadastro",
  "ordem": 4,
  "obrigatoria": true,
  "opcoes": [{ "valor": "Sudeste", "rotulo": "Sudeste" }]
}
```

O exemplo reduz as opções apenas para ilustrar a estrutura; o seed publica
as seis regiões. Os valores reais seguem os protótipos, inclusive `F`, `M`,
`onivora`, `leite`, `dm2`, `cafe` e demais IDs existentes.

Exemplo de envio completo:

```json
{
  "nome": "Ana",
  "pronome": "ela/dela",
  "data_nascimento": "1996-05-10",
  "regiao": "Sudeste",
  "altura": 1.65,
  "peso": 62,
  "sexo": "F",
  "gestante": false,
  "amamentando": false,
  "pal": 1.55,
  "estilo_alimentar": "onivora",
  "alergias": ["leite"],
  "alergia_outra": "",
  "intolerancias": [],
  "intolerancia_outra": "",
  "condicoes_saude": [],
  "refeicoes": ["cafe", "almoco", "jantar"],
  "nao_gosta": "jiló, fígado"
}
```

Resposta individual continua usando `pergunta` e `resposta`; o segundo campo
aceita agora o tipo JSON da pergunta. Respostas HTTP continuam sem o conteúdo.
Metadados incluem identidade e horário para distinguir envios históricos.
Campos desconhecidos são rejeitados no novo contrato.

## Persistência e compatibilidade

- Um módulo de catálogo define enums, rótulos e as 18 perguntas do cadastro.
- A migração adiciona metadados e infere tipos legados sem tocar no ciphertext.
- Um discriminador de formato distingue o texto legado do novo JSON tipado.
- Valores tipados são serializados em JSON antes da criptografia existente.
- O leitor interno autorizado mantém suporte ao texto legado e lê os novos
  valores sem atribuir credencial de decifragem à API pública.
- Não adicionar unicidade global usuário/pergunta: isso destruiria ou impediria
  históricos já possíveis. POST acrescenta; PATCH substitui resposta identificada.
- Bloquear alteração de tipo, opções e limites em perguntas já respondidas.
- O seed cria somente perguntas ausentes por código estável, com UUID estável;
  customizações existentes não são sobrescritas silenciosamente.
- `seed_catalog` também provisiona perguntas quando já há alimentos. O catálogo
  alimentar continua com sua política atual de preservação.

## Execução

1. Execução sequencial no agente principal, sem delegação.
2. Objetos de valor e agregado puros contêm invariantes; serializers adaptam
   HTTP; o caso de uso coordena a transação por uma porta de repositório.
3. Adaptador Django bloqueia contratos e persiste valores cifrados. A migração
   aditiva é gerada e verificada em PostgreSQL descartável.
4. Revisões de segurança e arquitetura são realizadas no mesmo agente, sem
   alegação de revisão independente.

## Validação T0–T4

Usar TDD vertical nos endpoints: escolha múltipla, número/data/booleano,
cadastro completo, falha atômica e proteção entre titulares. Verificar retenção
de ciphertext e compatibilidade com respostas anteriores.

Executar check do Django, geração e ausência de drift de migrações, testes
focados e toda a suíte da API. Aplicar migrações em PostgreSQL de teste e validar
seed repetido, inclusive com alimentos existentes. Conferir OpenAPI e executar
smoke HTTP em instância local isolada com chave RSA descartável.

Não alterar frontend nem dados operacionais para testar. A raiz não define os
scripts Acrux `validate:changed`/`validate`; registrar isso e usar os comandos
reais do pacote Django. Alterações preexistentes no web-app ficam fora do diff.

## Riscos e limites

A API não pode recuperar o conteúdo das respostas para preencher uma edição
no frontend sem uma mudança explícita de segurança posterior. O contrato desta
etapa preserva essa restrição. Apenas coleta e validação estrutural são
implementadas; um cadastro aceito não significa elegibilidade clínica.
