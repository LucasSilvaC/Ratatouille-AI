# Integração de autenticação

Complexidade DEEP. O fluxo recebe credenciais, cria sessões e cruza a fronteira entre Next.js e Django.

1. Usar as rotas de conta Django como autoridade de cadastro, credenciais, expiração, recuperação e perfil. Configurar a origem pública do link para a chamada interna pelo servidor web.
2. Usar Server Actions e um adaptador HTTP de servidor. As ações validam as entradas e atualizam cookies HttpOnly. A área de conta verifica o perfil na API usando o token e só apresenta os campos necessários.
3. Compor telas com os átomos existentes, um view model de formulário e um layout editorial compartilhado. Validar com testes de contrato da API, fluxo no Chromium, lint, tipos, suíte web e build.

A implementação usa a autorização do pedido e os contratos de conta já estabelecidos. A adaptação web não requer migração nem decisão adicional sobre o cadastro do piloto.
