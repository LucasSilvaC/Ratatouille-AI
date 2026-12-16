# Planejamento integrado ao Django

As rotas `/` e `/formulario` usam `apps/web/src/features/planning`. A experiência
anterior em `features/planner` permanece como código demonstrativo histórico.
Para executar, siga `infra/README.md` e `apps/api/README.md`: o planejamento exige
API Django, catálogo PostgreSQL e sessão autenticada. Variáveis ficam em `infra/.env`.

## Perfil e análise

Salvar usa a ação e o PUT de perfil existentes. O bloco “Análise do seu perfil”
mostra o resultado persistido, incluindo estado canônico, status público, avisos,
pendências, bloqueios, restrições e fontes expansíveis. Alterações no formulário
marcam a análise salva como desatualizada. As orientações locais validam preenchimento;
declarações clínicas válidas continuam chegando ao servidor para avaliação.

`PERMITIDO` e `COM_CUIDADOS` são estados canônicos distintos de `PENDENTE` e
`NAO_PERMITIDO`. Eles também diferem do status público `ATENDE/PARCIAL/BLOQUEIA`.
Ausência de entrada executável, pendências ou bloqueios impedem geração. Sugestões
RAG e evidências bibliográficas permanecem consultivas; não há aprovação clínica
pelo cliente nem botão para remover políticas obrigatórias.

## Preferências e dias

“Ajustar minhas preferências”, junto ao título semanal, abre um modal Radix
centralizado e responsivo, com fechamento sempre visível no cabeçalho. Uma grade
de emojis apresenta os alimentos vetados e permite consultar motivos, origem e
fontes. Os controles estruturados funcionam sem LLM:
`preferencias`, `metas_macro`, `evitar_alimento` e `preferir_menos` passam por
ViewModel → Server Action → serviço/porta → gateway Django. JWT e renovação ficam
no servidor. Faixas nutricionais são somente leitura e já chegam em porcentagens.

Evitar é veto; ver menos é preferência flexível e não remove um veto existente.
Revisão visual precede cada mutação. Cancelar não executa a alteração. O serviço
confere `sessao_ativa_id` antes de operar e após a mutação. A data exibida é a da
sessão consultada, que pode diferir do dia selecionado no calendário.

O GET da sessão fornece a versão atual. No contrato Django existente, até consultas
estruturadas ao executor incrementam a versão; a consulta de metas usa a versão
retornada pela consulta de preferências. O painel conserva a versão final para a
confirmação. `409` descarta a revisão, recarrega e exige nova revisão; não repete a
mutação. `401`, sessão ausente/expirada, `429` e `503` recebem mensagens de recuperação.

Sem sessão ativa válida, a pessoa pode preparar explicitamente o dia selecionado,
após confirmação de substituição de suas opções/ escolhas. Nenhuma sessão independente
é criada silenciosamente. Após alterar preferências, perfil e dias são recarregados;
dias com `precisa_revalidacao` não aceitam escolhas ou trocas. Regenerar um dia pede
confirmação e preserva os demais. A semana nunca é regenerada automaticamente.

As preferências são sincronizadas pelo Django ao perfil somente para a sessão ativa.
Se outra operação desvincular a sessão durante uma alteração, o serviço retorna
conflito em vez de anunciar persistência global. Nenhum contrato/backend novo foi
necessário. Escolhas, trocas e `novo_dia` da sessão não são expostos como mudanças
salvas no calendário por esse painel. A conversa opcional continua disponível na API Django, sem
interface de chat nesta entrega.

## Troca individual de alimentos

Na página `/`, os detalhes de cada refeição oferecem um ícone de troca por
alimento. O modal consulta `dias/{data}/substitutos/` via Server Action e gateway
Django. O Planejador usa o SOM para encontrar candidatos e aplica os filtros
determinísticos do perfil e a avaliação nutricional da refeição.

“Buscar outras opções” amplia a consulta de seis para até vinte candidatos e
exibe apenas alternativas ainda não apresentadas no modal. A busca é ordenada
por semelhança, não aleatória; quando não há mais candidatos, isso é informado.
Consultar ou cancelar não altera o dia. Cancelar durante a consulta descarta
respostas tardias.

“Aplicar troca” chama `dias/{data}/trocar/` com a versão revisada do dia. A API
revalida e persiste somente o alimento da opção indicada. A interface atualiza
porção, nutrientes, calendário e próxima refeição com a resposta canônica.
Conflitos descartam a revisão e recarregam perfil e dias, sem repetir a troca.
Dias desatualizados ou perfis impedidos não permitem substituições.

## Validação

Testes unitários cobrem ações/gateway com HTTP simulado, estados canônicos,
preferências, conflitos, cancelamento, sessão expirada e dias desatualizados.
Os testes de navegador da integração usam uma API HTTP de teste isolada, sem
provedor LLM ou dados reais. A configuração e inicialização ficam em `infra/`.
Eles não substituem um teste de implantação com Django/PostgreSQL reais.

Execute pela raiz:

```powershell
pnpm lint
pnpm typecheck
pnpm test:unit
pnpm build
pnpm --filter @ratatouille/web exec playwright test --config ../../infra/playwright.planning.config.ts
```

A configuração de navegador inicia uma API de teste em `8101` e uma cópia isolada
do web-app em `3101`, preservando um servidor de desenvolvimento já aberto. Os
cenários cobrem desktop e celular, foco, Escape, cancelamento, persistência após
reload, análise salva desatualizada e regeneração explícita. Os artefatos ficam
em `apps/web/test-results/planning-integration` e a cópia temporária em
`test-results/`, ambos ignorados pelo Git.
