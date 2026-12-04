# Plano de integração

Base: `fa7d9ce`; origem: `origin/feat/montador-llm` (`54f5afe`).
Spec: [spec.md](spec.md). Complexidade: DEEP; SDD full; execução sequencial.

## Decisões autorizadas

Manter `packages/agents/agent-planejador/` como implementação canônica. Adaptar
o cliente LLM a essa implementação. FastAPI é um adaptador temporário, a ser
substituído por Django posteriormente; nenhuma regra deve depender de FastAPI.
As respostas do usuário aprovam idade mínima de 18 anos e o comportamento de PAL.

## Sequência

1. Fazer merge sem commit; resolver caminhos migrados sem ressuscitar o motor antigo.
2. Adaptar testes de contrato do Guardião, comprovar falha e portar idade/PAL
   às ferramentas nutricionais e ao schema atuais, preservando a decomposição.
3. Adaptar FastAPI aos imports atuais e às validações do executor. Manter sessões
   em memória e execução local em um único processo, sem exposição pública.
4. Incorporar o pacote TypeScript do Montador. Manter dependências no pacote,
   configuração e inicialização em `infra/`, somente lockfile pnpm na raiz.
5. Preservar mudanças das duas branches nos manifests/CI e gerar o lockfile pnpm.
6. Validar contratos Python/API, testes do LLM com provedor simulado, typecheck,
   instalação e checks relevantes do workspace. Documentar limitações e criar
   o merge commit após revisão arquitetural e de segurança.

## Validação e riscos

T0–T3: sintaxe, formatação, tipos, testes de regressão do Planejador,
compatibilidade legada, contrato Guardião e API; testes de ferramentas e LLM.
T4: instalação congelada do workspace e checks existentes quando disponíveis.
O catálogo completo está ausente; usar dados reais controlados nos testes e
informar os testes dependentes desse catálogo que não puderem ser executados.
Sem chamar LLM real ou expor servidor na rede. Baseline: 51 testes do Planejador
e 1 de compatibilidade passando; 29 casos exigem o catálogo ausente.
