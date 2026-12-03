# Plano: agente Planejador

Spec: [spec.md](spec.md). Decisão de destino autorizada pelo usuário; implementação
reversível local, sem nova decisão de produto ou implantação.

1. Mover o pacote agents anterior para packages/agents/example. Renomear seu namespace
   e distribuição para ratatouille_agents_example / ratatouille-agents-example para
   permitir instalação simultânea, corrigindo a localização de infra/.env.
2. Mover o coordenador de recommendation para
   ratatouille_agents.agents.planejador.agent; ferramentas ficam em tools, dados em data.
   Não modificar os algoritmos nutricionais. Manter estados/cache existentes no agente.
3. Migrar testes, treinamento e demonstração. Preservar módulos src.* antigos como
   aliases para a implementação canônica; recommendation depende de agents, nunca o inverso.
4. Adicionar executor com registro fechado de ferramentas e validação JSON Schema;
   fornecer CLI JSON e documentar modelos/prompts/API futuros sem implementações fictícias.
5. Ajustar empacotamento, lock de compatibilidade, CI e documentação/ignores.

## Validação T0–T4

TDD na entrada pública do executor: metas com despensa controlada; rejeição de
ferramentas/argumentos inválidos; manutenção de regras; ciclo de escolha e estado.
Regressão dos testes migrados e Nutripédia isolada. Comparar falhas com baseline.
Construir e instalar wheels em ambiente isolado, testar imports de compatibilidade,
artefatos de dados e CLI. Revisão sequencial de arquitetura e segurança no diff.
Sem testes web: nenhum comportamento web é alterado.

## Riscos

Catálogo ausente impede regressão completa e execução padrão. Estado aprendido não
é uma sessão persistida; nenhuma persistência é adicionada. example fica fora do
wheel principal e seus extras pesados permanecem opcionais.
