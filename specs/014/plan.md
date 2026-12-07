# Plano aprovado pela solicitação

Preservar trabalho local das specs 012/013. Executar três frentes autorizadas:
snapshots puros no agente; transporte DRF e testes; infraestrutura e documentação.
O agente principal integra aplicação, repositório, cifragem e migração aditiva.

Sessão Django: UUID, titular, versão, ciphertext e expiração. Ciphertext AES-GCM
com chave HKDF derivada da SECRET_KEY, propósito próprio e contexto vinculado a
UUID/titular. Não lê respostas cifradas KMS. Rotação da SECRET_KEY exige migração
das sessões ou sua recriação; não afeta o formato do questionário.

Sessão armazena snapshot do catálogo utilizado, entrada, motor e conversa. Isso
evita reinterpretar opções antigas após atualização do catálogo e permite
reinício/múltiplos workers sem depender de globais. Limite de payload cifrado e
quantidade por titular. TTL fixo 24h e comando de limpeza de expiradas.
O snapshot guarda opções e estado do gerador aleatório; caches de combinações
e atributos auxiliares são reconstruídos. O catálogo mantém a precisão dos
floats Python, sem arredondamento adicional na serialização JSON.

Aplicação restaura um objeto local por requisição e grava via compare-and-swap
`id + titular + versão + validade`. Uma requisição concorrente perde com 409;
nenhum efeito no motor é persistido antes do CAS. A chamada externa pode ter custo
mesmo quando ocorre conflito, documentado; não há retry automático de operações.

Ferramentas usam executor/schema existentes e envelope v1. Conversa usa modelo
injetável, no máximo quatro passos; confirmação não precisa chamar provedor.
Falha externa descarta o objeto local; estado persistido permanece inalterado.
Mutação direta invalida propostas/histórico da conversa para evitar contexto antigo.

TDD por comportamento: roundtrip/continuidade; titularidade e versão; cifragem;
conversa/confirmar; contrato HTTP; regressão Django e pacote; build/lock/Compose.
PostgreSQL de testes isolado. Sem deploy, migração operacional ou chamadas OpenAI.

## Simplificações de 2026-12-07

Solicitação autorizada pelo usuário com subagentes. Complexidade STANDARD,
plano leve, preservando contratos e formato de armazenamento existentes.

- Derivar as opções do serializer HTTP do catálogo canônico de ferramentas.
- Consultar metadados usando a entrada e a data persistidas, com a calculadora
  existente, sem restaurar o Planejador ou materializar o catálogo em DataFrames.
- Preservar a cópia do catálogo por sessão: sua remoção mudaria a garantia de
  continuidade das opções exibidas e exigiria outro desenho de versionamento.

TDD nas duas frentes; revisão integrada e regressão Django/OpenAPI. Sem migração
adicional, alteração de autenticação ou chamadas ao provedor.
