# Acesso à conta pelo web app

- Entrar com nome de usuário e senha em `/login`.
- Criar conta em `/cadastro` onde o Django permite cadastro local. No piloto, exibir a orientação sobre convites quando a API negar o cadastro.
- Solicitar recuperação por e-mail em `/redefinir-senha`, com a mesma confirmação para endereços cadastrados e desconhecidos. O link abre o formulário de senha do Django e usa uma origem acessível pelo navegador.
- Mostrar a área `/conta` somente após o Django validar a sessão e o acesso ao perfil. Renovar o acesso quando necessário enquanto houver um token de renovação válido. Encerrar a sessão web ao sair.
- Usar o tema de `design/`, com layout responsivo, controles acessíveis e animação que respeite a preferência por movimento reduzido.

O planejamento demonstrativo fica na página inicial protegida. O proxy valida a sessão no Django antes de liberar as rotas do web app. Login, cadastro e recuperação aceitam visitantes.
