# Definição dos agentes

Poderá conter guardiao.py e chef_regional.py. Cada agente terá responsabilidade, ferramentas permitidas e saída estruturada. Não terá acesso irrestrito ao banco ou execução livre de SQL.

O núcleo inicial do Guardião está em `guardiao.py`: modelos Pydantic do cadastro e da saída,
validação das regras já confirmadas e consolidação determinística do status. O adaptador do
protótipo local consulta a Nutripédia e preserva respostas e fontes; `guardiao_llm.py` pode
extrair uma sugestão preliminar com o GPT-6 Luna, sempre pendente de avaliação e sem efeito
sobre status ou restrições. Políticas estruturadas aprovadas e integração com o Planejador
ainda não estão conectadas.
