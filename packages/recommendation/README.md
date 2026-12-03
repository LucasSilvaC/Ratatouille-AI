# Compatibilidade de recommendation

A implementação foi migrada para o agente
[`Planejador` em packages/agents](../agents/agent-planejador/README.md).
Este pacote mantém os imports `from src import Planejador` e `src.*` usados
pelos consumidores antigos, delegando ao pacote `ratatouille-agents`.
Não contém uma segunda implementação nem depende dos exemplos da Nutripédia.

Instalação pela raiz:

```powershell
python -m pip install -e packages/agents/agent-planejador -e packages/recommendation
python -m pytest packages/recommendation/tests
```

Com uv, `uv sync --project packages/recommendation` resolve agents pelo caminho
local declarado no pyproject. Novos consumidores devem importar:

```python
from ratatouille_agents.agents.planejador import Planejador, ExecutorPlanejador
```

Ferramentas, schema de entrada, dados, testes, scripts e demonstração agora ficam
em `packages/agents/agent-planejador`. O guia anterior do motor foi preservado em
[`agents/agent-planejador/docs/motor.md`](../agents/agent-planejador/docs/motor.md). O arquivo `despensa.csv` já estava
ausente e continua necessário para executar o planejamento padrão.
