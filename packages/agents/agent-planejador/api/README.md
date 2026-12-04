# Fronteira de integração

O servidor HTTP temporário é a [FastAPI](../../../../apps/ai-api/README.md),
que será substituída pela API Django. A CLI e consumidores Python criam Planejador a
partir de uma entrada estruturada e usam ExecutorPlanejador.executar(nome, argumentos).
O catálogo JSON Schema é retornado por ferramentas().

O adaptador atual usa esse mesmo executor para as ferramentas e limita as sessões
em memória. A inicialização local fica em `infra/`, somente em loopback e com
chamadas serializadas. A integração Django deverá autenticar/autorizar o acesso
ao perfil e à sessão e conectar catálogo e memória persistente. Não compartilhar
uma instância entre pessoas nem executar chamadas concorrentes na mesma sessão.
O executor local não implementa autorização, persistência ou idempotência.
