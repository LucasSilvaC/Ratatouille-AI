# Catálogo de ingredientes

- A página inicial oferece acesso a `/ingredientes`. Usuários autenticados podem consultar a tabela de alimentos do Django.
- A consulta oferece busca por descrição, código ou classe, filtro por código exato e classe e paginação. Cards e tabela apresentam o mesmo resultado, com detalhes expansíveis.
- A equipe pode criar, editar e excluir ingredientes. O código de um ingrediente existente é imutável. A exclusão exige confirmação e o Django protege registros com vínculos.
- A tela apresenta estados de carregamento, lista vazia, falha de consulta e erros nas operações.
