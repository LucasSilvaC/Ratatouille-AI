# Fichas da Nutripédia

Textos curtos escritos pelo grupo, um por alergia, intolerância, doença ou estilo alimentar,
a partir de fontes oficiais. Diferente dos PDFs, as fichas ficam no Git: o texto é nosso e
cada ficha cita de onde tirou cada coisa. Elas entram no índice da Nutripédia junto com os
PDFs (um trecho por seção) e servem para o Guardião explicar e apertar as regras. Quem decide
o que excluir continua sendo o código.

Nenhuma ficha foi revisada por nutricionista ainda. Isso está escrito no cabeçalho de cada uma.

## Pastas

| Pasta            | Fichas | Conteúdo                                                      |
| ---------------- | ------ | ------------------------------------------------------------- |
| `alergias/`      | 10     | As 20 alergias do cadastro em 9 fichas e uma de regras gerais |
| `intolerancias/` | 7      | Uma por intolerância do cadastro                              |
| `doencas/`       | 25     | Uma por doença do cadastro                                    |
| `estilos/`       | 8      | Uma por estilo do cadastro e uma geral sobre vegetarianismo   |

As 14 doenças que o app não atende têm fichas curtas, que explicam o encaminhamento. Todas
têm fonte conferida; a seção Fontes de cada uma diz qual e quando.

## Molde

```markdown
# Alergia a X

Tipo: alergia. Item do cadastro: X. Restrição no app: alergia_x. Status: atende, com exclusão
lógica. Revisão por nutricionista: pendente.

## O que excluir

## Onde costuma aparecer

## Cuidados

## Quando bloquear

## Fontes
```

- Cada seção vira um trecho que começa com o título da ficha e o da seção; escreva cada uma
  para ser entendida sozinha.
- O cabeçalho (antes da primeira seção) e a seção Fontes não entram na busca.
- Escreva com as próprias palavras; não copie trechos das fontes.
- Ao criar ou editar uma ficha, o índice é recriado na próxima execução.
