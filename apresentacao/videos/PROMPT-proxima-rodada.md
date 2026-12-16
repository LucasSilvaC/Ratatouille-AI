# Prompt: nova rodada do vídeo pitch

> Cole tudo abaixo da linha num agente novo, aberto na raiz do repositório `ratatouille-ai`.

---

Você vai refazer o vídeo pitch do RatatouilleAI que está em `apresentacao/videos/`.

## Leia antes de mexer

1. `apresentacao/videos/HANDOFF.md`: estado atual, como regerar o vídeo e os clipes, e os limites do ffmpeg local. Tudo o que ele diz continua valendo, a não ser o que esta lista muda.
2. `apresentacao/AGENTS.md` e `apresentacao/videos/README.md`.
3. A solução atual, para descobrir os agentes e as funcionalidades reais. Não use a lista antiga do vídeo.
   - `docs/apresentacao/docs/Entrega 2 - CNV - Documentação da Solução Multiagente.docx`; se não existir nesse caminho, procure o `.docx` com esse nome no repositório.
   - `packages/agents/agent-planejador/`: `README.md`, `agent.py`, `executor.py`, `conversa.py`, `dialogo/`, `tools/`, `docs/`.
   - `apps/web/`: `AGENTS.md`, `src/` (rotas e telas) e `tests/e2e/`.

## O que mudar

1. **Duração:** cerca de 40 s (antes eram 30). Reescreva a linha do tempo e os tempos de `CLIPES`, `RATOS` e `render(t)`. Ajuste `musica.js` para 40 s, mantendo os cortes na batida (120 BPM, um tempo = 0,5 s).
2. **Pouco texto no que passa rápido:** em qualquer cena curta, mostre só o tópico, em uma ou duas palavras por item. Não use frases descritivas embaixo, como nos cards da cena da equipe, que hoje ninguém consegue ler. Só deixe frase onde o tempo de tela permitir ler com calma, mais ou menos 1 s para cada 3 palavras.
3. **Tire o Roteador:** ele não existe mais. Confirme nos documentos e no código quais agentes ou papéis existem hoje e use só esses, com o ratinho 3D genérico que combinar com cada um. Continuam proibidos os personalizados: `loira`, `forte`, `careca`, `ondulada`, `bone`, `topete`, `pooh`, `fisico`, `mental`, `financeiro`.
4. **Mais telas e mais funcionalidade do app:**
   - Entre com uma conta local que já tenha planejamento. Mantenha as credenciais fora dos arquivos versionados e passe-as ao `ferramentas/clipes.cjs` por um JSON fora do repositório, como o HANDOFF explica.
   - Grave clipes novos com cursor, cliques, digitação e rolagem:
     - a semana já planejada, com refeições reais;
     - abrir uma refeição e ver os detalhes;
     - **trocar um alimento usando a rede neural** (a sugestão de substituição do app), mostrando o antes e o depois e o fluxo de aprovar ou cancelar, se houver;
     - as outras funcionalidades que você encontrar no app e valham mostrar: perfil, Guardião bloqueando, catálogo, celular.
   - Os clipes em que a semana aparecia vazia devem ser substituídos pelos novos.
   - Se uma funcionalidade falhar no backend, não finja: mostre o que funciona e relate o problema.
5. **Mais trocadilhos de cozinha:** nada de "Brigada de agentes". Use títulos curtos de cozinha, como "Equipe de cozinha", "Mise en place", "Saiu do forno", "Troca no cardápio", "Chef de partida" e "Prova do chef". Mantenha o tom leve e em pt-BR, sem inventar métricas, e mantenha o aviso "Não substitui orientação de profissional de saúde."

## Continua igual

- Ratinhos 3D verdes de `../ratinhos.js`, só o elenco genérico.
- Tokens de `design/`, tudo offline e o formato de launch video.
- Muito motion, com os cortes caindo na batida.

## Entrega

1. Atualize:
   - `pitch.html`, `musica.js` e `clipes/`;
   - `README.md` e `HANDOFF.md`, com a nova linha do tempo e os novos clipes.
2. Regere `pitch-ratatouille.webm` seguindo o HANDOFF: quadros → JPEG → VP9 → trilha Opus → `-c copy`.
3. Confirme:
   - a duração com o ffmpeg;
   - que os picos de áudio ficam abaixo de 1, com `nivel.cjs`.
4. Confira prints de cada cena para checar se nada se sobrepõe, se o texto dá para ler no tempo de tela e se os ratinhos aparecem.
5. Não commite, não mexa nos conflitos de merge do repositório e desligue os servidores que você subir.
6. Ao final, relate o que mudou, quais checagens rodaram e o que ficou de fora.
