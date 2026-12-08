# Avaliações de agentes

Futuros cenários e métricas para aderência a restrições, validade dos IDs, diversidade, latência, custo e qualidade das substituições. Usar dados sintéticos ou adequadamente anonimizados.

Status: `nutripedia/` avalia o RAG (acerto da busca, recusa fora do tema, citação e fidelidade).
`guardiao/` permite avaliar manualmente, em uma planilha local, as respostas da Nutripédia e
as sugestões preliminares do GPT-6 Luna para condições do cadastro e termos fora dele.

Para consultar todas as declarações da matriz do Guardião (estilos, alergias, intolerâncias
e condições) e preencher somente as colunas de sugestão, execute na raiz:

```powershell
.\.venv\Scripts\python.exe .\packages\agents\evals\guardiao\avaliar.py --matriz
```

O comando envia apenas a categoria e a declaração, além dos trechos recuperados, aos
provedores configurados em `infra/.env`. Sugestões e referências permanecem como rascunho;
os IDs do Planejador não são inferidos pelo modelo nem ativados pelo comando.
