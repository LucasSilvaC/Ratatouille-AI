# Migração do Guardião

Origem funcional: `4cc7aaf7a0d256556ac5d607b84606fd5805424d`.
Base arquitetural: `154ab765fed5f0be78c65f6e62390d965788ebaa`.

O novo pacote transpõe os contratos e o núcleo Guardião, o adaptador de integração
originalmente localizado em `apps/ai-api`, a Nutripédia e seus testes. O único
transporte de produção é Django; este pacote não inclui servidor HTTP.

Diferenças deliberadas:

- S1: sugestões LLM permanecem rascunhos. `ATENDE` com citação e ID válido nunca
  cria regra operacional nem substitui a política aprovada. `NAO_ATENDE` e
  `INCONCLUSIVO` tornam o caso pendente, inclusive diante de política permissiva.
- A integração ignora regras sugeridas como fonte de autorização e exige
  políticas carregadas no servidor para condições de saúde.
- O peso máximo estrutural passa de 250 para 300 kg para preservar o contrato
  Django existente; as faixas de elegibilidade por IMC continuam aplicadas.
- A data da análise é injetável; os testes usam datas fixas.
- O índice usa SHA-256 dos documentos e identidade/dimensão do embedding.
  O mecanismo anterior não detectava edições de mesmo tamanho ou PDF substituído.
- Diretório gravável de PDFs/índice e fichas distribuídas são independentes.
- Falhas RAG com resposta malformada permanecem explícitas e pendentes; bloqueios
  determinísticos dispensam envio desnecessário ao provedor. Logs não incluem a
  mensagem privada de erros dos provedores.
- O extrator possui `close()` para encerrar o cliente do provedor ao fim do uso.

Os 50 documentos de fichas, seu README, a matriz de 66 linhas, as expectativas
manuais e a planilha sanitizada mantêm os bytes originais. Nenhuma aprovação
clínica foi criada. Os documentos em `docs/` são referências históricas; algumas
passagens contradizem S1 e não descrevem autorização vigente.

Os testes de API FastAPI são requisitos de migração, não transporte restaurado.
Seus testes de parser e de matriz foram adaptados neste pacote; os fluxos HTTP
são cobertos pelo Django. As fixtures em `tests/dados` são dados fictícios da origem.
O HTML em `tests/fixtures/cadastro.html` é lido apenas para catalogar os 25 casos
originais de avaliação; não é servido nem integra a wheel de produção.

Validação desta frente: 134 testes passaram sem rede, pypdf/embedding/provedores
reais; `compileall` passou; a wheel inclui as 50 fichas e a matriz, sem testes.
Os ciclos red/green verificaram promoção indevida, edição de mesmo tamanho,
troca do modelo, limite de peso, data de referência, diretório de dados, veto
monotônico e fechamento do SDK. A comparação integral de dados foi executada
contra os blobs Git dos commits acima.
