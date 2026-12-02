# Definição dos agentes

Poderá conter guardiao.py e chef_regional.py. Cada agente terá responsabilidade, ferramentas permitidas e saída estruturada. Não terá acesso irrestrito ao banco ou execução livre de SQL.

O núcleo inicial do Guardião está em `guardiao.py`: modelos Pydantic do cadastro e da saída,
validação das regras já confirmadas e consolidação determinística do status. Integrações com
LLM, Nutripédia e Planejador ainda não estão conectadas.
