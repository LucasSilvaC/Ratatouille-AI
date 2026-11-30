# Implementação do catálogo

- Reutilizar `/api/alimentos/` e `/api/classes/`, encaminhando o token da sessão no servidor. A resposta de metadados do Django informa se o formulário de criação deve ser exibido.
- Concentrar a integração HTTP na infraestrutura do web e a validação de entrada nas Server Actions. A feature de ingredientes organiza componentes e view model conforme os padrões do app.
- Validar a integração com respostas representativas do Django, executar lint, checagem TypeScript e regressões de ambos os apps, e exercitar consulta e CRUD no navegador em ambiente de teste.
