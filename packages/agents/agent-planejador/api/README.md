# Fronteira de integração

Sem servidor HTTP nesta etapa. A CLI e consumidores Python criam Planejador a
partir de uma entrada estruturada e usam ExecutorPlanejador.executar(nome, argumentos).
O catálogo JSON Schema é retornado por ferramentas().

Futuramente, apps/ai-api será o adaptador HTTP e apps/ai-worker executará jobs.
Essas aplicações deverão autenticar/autorizar o acesso ao perfil e à sessão,
conectar catálogo e memória, limitar chamadas e serializar a saída. Não compartilhar
uma instância entre pessoas nem executar chamadas concorrentes na mesma sessão.
O executor local não implementa autorização, persistência ou idempotência.
