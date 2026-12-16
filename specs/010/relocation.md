# Organização por agente

Data: 2026-12-03. Ajuste solicitado após a implementação inicial.
Complexidade STANDARD, SDD light: movimento mecânico e reversível, sem alteração
de algoritmos, namespace Python ou contratos das ferramentas.

## Escopo executado

`packages/agents` passou a conter somente um índice README e os projetos irmãos
`example/` e `agent-planejador/`. Todos os fontes, dados, testes, documentação,
demonstração, scripts, pyproject e lockfile do Planejador ficam em agent-planejador.
O conteúdo anterior continua em example. A dependência local de recommendation,
seu lockfile, os comandos da CI e os guias foram ajustados ao novo caminho.
Os comandos e caminhos dos relatórios anteriores registram o estado daquela entrega;
os comandos atuais estão no README do agente.

## Validação

- Instalação editável do Planejador no novo caminho em ambiente virtual isolado.
- 51 testes aprovados no Planejador; 29 casos de catálogo não selecionados.
- 25 testes aprovados de compatibilidade e exemplos.
- Import do pacote confirmado no novo diretório e CLI validada com oito ferramentas.
- Lockfiles agents/recommendation conferidos com uv; Prettier e diff check aprovados.

## Revisão e limitações

Revisão local dos caminhos e da CI; sem overlays adicionais ou novas skills.
Não houve mudança de comportamento que exigisse novos testes. O catálogo
despensa.csv permanece ausente, como registrado no relatório inicial, e a suíte
completa de catálogo não foi repetida neste ajuste. Nenhuma integração web alterada.
