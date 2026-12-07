# Recomendações nutricionais na estrutura atual

Data: 2026-12-07. Complexidade DEEP. SDD full.

Autorização: solicitação de portar `feat/montador-llm-nutricionista` para
`feat/recommendation-ddd-refactor`, preservando a organização atual. Escopo definido
pelos commits `07489d4` e `40671d4`; sem novas decisões clínicas ou migrações.

## Aceitação

1. Perfil aceita 3 ou 5 refeições, inclusive lista explícita; padrão 5. Lista tem
   precedência e combinações diferentes são recusadas. Python mantém repartição
   legada de 4 refeições para compatibilidade.
2. Metas incluem carboidrato de referência 60%, proteína 15%, gordura 25% e faixa
   de gordura 20–30%; ferro e B12 conforme os commits, com aviso para veganos.
3. Montagem ajusta carboidrato equilibrando porções típicas, aplica escala pela
   refeição POF e verifica energia após arredondamento. Preserva restrições.
4. Amostragem filtra itens inadequados, limita diversidade por grupo e preserva
   subtipos de proteína. Seleção prioriza proteínas diferentes no mesmo dia e
   corta bem-estar por subtipo, mantendo aprendizado LinUCB e confirmações.
5. Despensa e TBCA com micronutrientes ficam em `data/`; script de comparação
   fica em `scripts/`, usando imports atuais. Nenhum diretório antigo é recriado.
6. Schemas, ferramentas, prompts e metadados Django concordam com o motor.
   Catálogo PostgreSQL transmite micronutrientes disponíveis sem exigir migração.
7. Regressão do pacote completo e testes dos consumidores Django são executados;
   limitações de ambiente e diferenças necessárias do porte são registradas.

Fora do escopo: frontend, treinamento SOM, integrações novas de LLM, migração de
banco operacional, merge/commit/push e validação clínica.
