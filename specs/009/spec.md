# Cadastro alimentar e questionário tipado

Status: implementada e validada em ambiente isolado em 2026-12-02. Veja [validação](validation.md).

## Objetivo

Receber todos os dados pessoais e alimentares dos dois protótipos de cadastro,
com tipos, unidades e opções verificáveis, preparando o contrato para a futura
integração do frontend. Os dois HTMLs são idênticos.

## Evidência atual

- O perfil oferece nome, idade, gênero, peso, altura e disposição; gênero não
  equivale a sexo biológico, nem disposição a PAL.
- Perguntas recebem opções textuais ou texto livre. Respostas recebem somente
  strings de até 500 caracteres e são cifradas antes da persistência.
- A API devolve metadados, sem conteúdo das respostas. Apenas o titular pode
  modificar suas respostas; staff administra perguntas.
- A região da despensa é informação do catálogo, não do usuário.
- O seed atual atende o catálogo alimentar; falta um catálogo de cadastro.

## Requisitos

1. Receber nome, pronome, nascimento, região, altura, peso, sexo biológico,
   gestação, amamentação, PAL, estilo alimentar, alergias, outra alergia,
   intolerâncias, outra intolerância, condições de saúde, refeições e alimentos
   de que a pessoa não gosta.
2. Representar texto, número, data, booleano, escolha única e escolha múltipla
   de maneira distinta, validando o valor antes de gravá-lo.
3. Preservar os IDs das opções dos protótipos. Separar valor e rótulo.
4. Disponibilizar por padrão todas as perguntas, em ordem, com unidade,
   obrigatoriedade e limites para orientar um formulário futuro.
5. Receber um cadastro completo de forma atômica: um valor inválido impede a
   gravação de todo o envio. Salvar rascunhos individuais permanece possível.
6. Diferenciar lista vazia, resposta negativa e pergunta não respondida.
7. Preservar perguntas, respostas cifradas e campos legados sem reinterpretar
   gênero como sexo, disposição como PAL ou idade como nascimento.
8. Preservar criptografia, isolamento entre usuários e ausência de conteúdo
   sensível nas respostas HTTP e nos logs.
9. Reexecutar o seed sem duplicar perguntas, apagar respostas ou sobrescrever
   customizações. Popular perguntas mesmo quando os alimentos já existem.
10. Confirmar migração, contrato HTTP, casos inválidos, isolamento e regressão
    da API, distinguindo ambiente de teste de ambiente operacional.

## Limites observados nos protótipos

| Entrada                | Contrato                                                   |
| ---------------------- | ---------------------------------------------------------- |
| nome                   | Texto opcional, até 60 caracteres                          |
| pronome                | Opcional: ela/dela, ele/dele, elu/delu                     |
| data_nascimento        | Data ISO, não futura, idade de 0 a 120 anos                |
| regiao                 | Brasil, Norte, Nordeste, Centro-Oeste, Sudeste, Sul        |
| altura                 | Metros, 1,00 a 2,50, precisão de 0,01                      |
| peso                   | Quilogramas, 30 a 300, precisão de 0,1                     |
| sexo                   | F ou M, distinto do gênero legado                          |
| gestante / amamentando | Booleanos; não aceitar resposta positiva com sexo M        |
| pal                    | Número de 1,40 a 2,40, precisão de 0,01                    |
| estilo_alimentar       | Uma das sete opções do protótipo                           |
| alergias               | Lista sem duplicatas entre as 20 opções; vazia permitida   |
| alergia_outra          | Texto opcional, até 120 caracteres                         |
| intolerancias          | Lista sem duplicatas entre as sete opções; vazia permitida |
| intolerancia_outra     | Texto opcional, até 120 caracteres                         |
| condicoes_saude        | Lista sem duplicatas entre as 25 opções; vazia permitida   |
| refeicoes              | Lista sem duplicatas entre as seis opções; ao menos uma    |
| nao_gosta              | Texto opcional, até 300 caracteres                         |

Nascimento, região, altura, peso, sexo, PAL, estilo e refeições são exigidos
no envio completo. Checkboxes omitidos têm valor falso; grupos opcionais
omitidos têm lista vazia. Valores padrão são publicados para a interface,
sem presumir uma resposta de saúde não fornecida.

## Decisões propostas

- O questionário tipado será a fonte dos dados do novo cadastro. Campos antigos
  do perfil continuam compatíveis e não recebem sincronização automática.
- Cada pergunta tem código estável, separado do texto apresentado e do UUID.
- A política atual de conteúdo cifrado e retorno somente de metadados permanece.
- Histórico de envios será preservado. Correção individual usa a identidade da
  resposta; um novo envio completo é um novo conjunto de respostas.
- Uma pergunta respondida não pode ter seu contrato de valores alterado em lugar;
  mudanças incompatíveis exigem nova versão/código, preservando interpretação.

## Fora do escopo

Frontend, integração com LLM, credenciais de simulação, decisões clínicas,
execução do Guardião, cálculo energético e integração automática ao planejador.
Idade, atividade derivada de PAL, calorias, restrições e status não são respostas
independentes a confiar ao cliente. Não reproduzir APLV como ausência de lactose.

## Aceitação

- Todos os 18 campos têm representação e validação documentadas.
- Valores fora dos enums, tipos incorretos e listas inválidas são rejeitados.
- Um cadastro válido é cifrado e salvo; um inválido não deixa gravação parcial.
- O seed funciona em base nova e com catálogo existente e pode ser repetido.
- Migrações não eliminam nem decifram dados anteriores.
- Testes de contrato e regressão passam e uma instância HTTP responde ao fluxo.

## Aprovação

O pedido de aplicar esta spec com autonomia autoriza fonte dos dados,
histórico, contrato e migração propostos. A migração operacional não foi
solicitada; a validação ocorre em PostgreSQL isolado.
