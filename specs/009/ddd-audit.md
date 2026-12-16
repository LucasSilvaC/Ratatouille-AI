# Auditoria DDD e janela de execução

Data: 2026-12-02. Complexidade DEEP; SDD full; escopo `apps/api`.
O pedido de aplicar a spec com autonomia autoriza o contrato e a migração
propostos. Execução sequencial: referências a autorizações antigas de
subagentes em `routing.md` não constituem uma nova instrução do usuário.

## Evidências e violações

- `diagnosis/serializers.py` contém as invariantes de opções e respostas.
  Extrair essas regras para domínio puro evita dependência do DRF.
- `apps/models.py` reúne persistência de contas, alimentos e questionário;
  não constitui domínio independente. Não será decomposto globalmente nesta
  entrega, pois isso atravessaria contextos fora da spec.
- Os arquivos do questionário têm menos de 300 linhas; não há candidato a
  god object nesse trecho. Os modelos ORM não serão apresentados como
  agregados de domínio.
- Não há domínio puro nem interfaces de repositório no trecho atual.
  A criptografia e a leitura interna já estão isoladas da apresentação.
- Não há consumidor de transições entre contextos nesta entrega; não criar
  eventos nem barramento sem consumidor. Conta e catálogo alimentar mantêm
  seus modelos; a integração usa somente IDs e valores serializáveis.

## Modelo e decomposição

Contexto: questionário alimentar. Contrato da pergunta e resposta tipada são
objetos de valor imutáveis; cadastro completo é a fronteira de consistência
para os 18 valores e a combinação sexo/gestação/amamentação.

1. Extrair validação tipada para domínio sem Django/DRF/criptografia.
2. Manter serializers como adaptadores de entrada e saída; mapear erros seguros.
3. Coordenar persistência por caso de uso e repositório, com transação no
   adaptador Django. Bloquear contratos enquanto grava ou altera respostas.
4. Acrescentar catálogo e seed sem compartilhar modelos com outros contextos.
5. Validar migração, compatibilidade cifrada, HTTP e regressão.

Porta do cadastro: `RegistrationRepository.transaction() -> ContextManager`,
`questions() -> tuple[RegistrationQuestion, ...]` e
`save(owner_id: int, registration: Registration) -> list[dict]`. O caso de uso
constrói o agregado com contratos bloqueados, dentro da transação, antes de
chamar `save`. O adaptador devolve metadados, nunca linhas ORM ou conteúdo
decifrado. Objetos de valor não exigem repositórios próprios.

## Validação

Base: HEAD e árvore inicialmente limpa. T0–T4 no pacote Django: baseline,
ciclos HTTP red/green, regressão, migração PostgreSQL e smoke HTTP isolado.
Não há scripts `validate:changed`/`validate` no package.json; usar comandos
Django reais. Banco operacional e frontend fora do escopo.
