# Handoff: vídeo pitch do RatatouilleAI

Continuação para outro agente. O vídeo fica em `docs/apresentacao/videos/` (`pitch.html`, `musica.js`, `clipes/`, `README.md` com o roteiro). Esta pasta (`apresentacao/videos/`, fora do git) guarda este HANDOFF e os scripts de `ferramentas/`. Regras da apresentação: tudo offline, abre com `file://`, sem CDN, fetch, módulos ou servidor.

## Estado atual (16/12/2026, segunda rodada)

- `pitch-ratatouille.webm`: 40 s, 1920×1080, 30 fps, VP9 e áudio Opus estéreo.
- `pitch.html`: o vídeo ao vivo. Espaço pausa, R reinicia, ←/→ avançam ou voltam 2 s. A música começa no primeiro clique ou tecla.
- `clipes/*.webm`: gravações reais do `apps/web` com cursor desenhado, cliques, digitação e rolagem:
  - `perfil` (12,44 s) e `catalogo` (8,32 s): da primeira rodada, com conta de teste.
  - `semana` (9,00 s), `celular` (10,52 s), `refeicao` (6,00 s) e `troca` (16,32 s): novos, com a conta local que já tem a semana planejada.
- Ratinhos: os 3D de massinha de `../assets/ratinhos.js`, **só o elenco genérico**. Usados: `chef`, `feira`, `garcom`, `guardiao`, `planejador`, `avaliador`.
  - `roteador` saiu: o Roteador não existe mais no código.
  - Não use os personalizados: `loira`, `forte`, `careca`, `ondulada`, `bone`, `topete`, `pooh`, `fisico`, `mental`, `financeiro`.
- `musica.js`: trilha lofi "francesa" sintetizada em Web Audio, a 120 BPM, 40 s. Os cortes caem na batida.
- `ferramentas/*.cjs`: scripts de gravação (detalhes abaixo). `quadros.cjs` lê a duração de `DURACAO` no `pitch.html`; `nivel.cjs` usa `Musica.DUR`.

## Pedidos do usuário que valem sempre

- Duração de 40 s (era 30 na primeira rodada).
- Ratos verdes, com o elenco genérico 3D.
- Telas reais do app, com movimento: cliques, rolagem e digitação, nunca prints parados.
- Muito motion.
- Seguir `design/`: creme `#F5ECD9`, terracota `#B9472B`, verde `#2D6A4F`, fontes Bricolage e Jakarta de `../assets/`.
- Referência de formato: o "launch video" de https://x.com/lucas_montano/status/2132226857252614225.
  - Mascote, texto grande, produto em janela, balões com ondinha.
  - Não copie texto nem personagens do vídeo.
- Mostrar a solução atual. O `.docx` (`docs/apresentacao/docs/Entrega 2 - CNV - Documentação da Solução Multiagente.docx`) ainda cita o Roteador, mas o código só tem o Guardião (`packages/agents/agent-guardiao`) e o Planejador (`packages/agents/agent-planejador`), com o papel de Avaliador (`tools/geracao_cardapio/avaliador_opcoes.py`) e a troca pela rede neural SOM (`tools/personalizacao_ml/substituicao_som.py`).
- Pouco texto no que passa rápido: em cena curta, só tópicos de uma ou duas palavras. Frase só onde dá para ler (~1 s a cada 3 palavras).
- Títulos com trocadilhos de cozinha ("Equipe de cozinha", "Mise en place", "Saiu do forno", "Prova do chef", "Troca no cardápio"). Nada de "brigada de agentes".
- Não inventar métricas. O "5.668 ingredientes" é o número real que o app mostra.
- Manter o aviso "Não substitui orientação de profissional de saúde."
- O vídeo é de uso local, então músicas que o usuário mandar podem entrar.

## Linha do tempo (`pitch.html`)

| s     | cena                                                     | ratinhos                               |
| ----- | -------------------------------------------------------- | -------------------------------------- |
| 0–2,5 | abertura verde, nome letra a letra                       | chef                                   |
| 2,5–5 | "O que eu como hoje?" e 4 chips de duas palavras         | feira passeando                        |
| 5–12  | clipe do perfil; Guardião bloqueia ~10 s                 | chef, depois guardiao (8,5 s)          |
| 12–15 | "Equipe de cozinha": 4 cards de uma palavra              | guardiao, planejador, avaliador, feira |
| 15–19 | "Mise en place": clipe do catálogo e contador 5.668      | garcom                                 |
| 19–24 | "Saiu do forno": clipe da semana (desktop) e celular     | planejador                             |
| 24–27 | "Prova do chef": clipe abrindo uma refeição              | avaliador                              |
| 27–36 | "Troca no cardápio": clipe da troca (cancelar e aplicar) | feira                                  |
| 36–40 | fechamento verde                                         | guardiao, chef, planejador, avaliador  |

Na cena da troca, os chips acompanham o clipe: Cancelar (29,1 s), Antes: Frango (30,6 s), Rede neural (31 s), Aplicar (33,2 s), Depois: Peixe (34,5 s).

Onde mexer no código:

- `RATOS`: agenda dos ratinhos (marcas `id, x, s, y, rumo, pose, passeio, entra, atraso`).
- `CLIPES`: início, fim e `vel` = duração do clipe ÷ duração da cena.
- `CENAS` e `DURACAO`: limites de cada cena e duração total.
- `render(t)`: a animação de cada cena.

## Como regerar o vídeo

O Playwright fica em `<repo>/node_modules/.pnpm/playwright@1.65.1/node_modules/playwright` (abaixo, `$PW`). O ffmpeg é o do Playwright: `%LOCALAPPDATA%/ms-playwright/ffmpeg-1013/ffmpeg-win64.exe`.

Limitações desse ffmpeg:

- só codifica `libvpx-vp9` e lê `mjpeg`/`matroska`;
- não tem PNG, stdin nem codificador de áudio;
- tem poucos filtros (sem `setpts`).

Use `-c copy` para juntar faixas.

1. **Quadros:** `node ferramentas/quadros.cjs $PW file:///<repo>/apresentacao/videos/pitch.html <pasta>`
   - Faz 1.200 prints a 30 fps usando `?gravar&quadro` e `window.passo(t)`.
   - Leva cerca de 11 min.
   - É retomável: pula PNGs que já existem.
   - Para conferir só alguns instantes, passe os tempos como 4º argumento: `"1.5,9,20"`.
   - Precisa de WebGL por software (o script já passa as flags SwiftShader).
2. **JPEG:** `node ferramentas/jpg.cjs $PW <pasta-png> <pasta-jpg>`. Depois concatene em ordem num `.mjpeg`: `ls jpg/q*.jpg | sort -V | xargs cat > todos.mjpeg`.
3. **Vídeo:** `ffmpeg -f image2pipe -framerate 30 -c:v mjpeg -i todos.mjpeg -c:v libvpx-vp9 -b:v 6M -deadline good -cpu-used 3 -row-mt 1 -pix_fmt yuv420p video.webm`
4. **Áudio:** `node ferramentas/audio.cjs $PW file:///.../pitch.html trilha.webm`. Ele renderiza `musica.js` e codifica em Opus via `MediaRecorder`. Para checar picos e RMS a cada 2,5 s, use `nivel.cjs`; o pico deve ficar abaixo de 1. Nos cortes que caem num tempo com bumbo, o bumbo extra do corte fica de fora, senão o pico passa de 1.
5. **Juntar:** `ffmpeg -i video.webm -i trilha.webm -map 0:v -map 1:a -c copy pitch-ratatouille.webm`

Não grave em tempo real (`recordVideo`), porque o WebGL por software perde quadros.

## Como regravar os clipes do app

1. Suba a API e o web-app: `pnpm infra:api` e `pnpm dev` (web em `http://127.0.0.1:3000`).
2. Use uma conta local que já tenha a semana planejada (nesta rodada, a conta `admin` que o usuário indicou). Para `perfil` e `catalogo` qualquer conta de teste serve; o cadastro redireciona para `/login?cadastro=ok`.
3. Salve as credenciais num JSON `{ "user": "...", "pass": "..." }` **fora do repositório** (por exemplo, no scratchpad da sessão). Não commite e não imprima.
4. Rode `node ferramentas/clipes.cjs $PW <conta.json> <pasta-saida> [nome-do-clipe,...]`.
   - Clipes: `perfil`, `catalogo`, `semana`, `refeicao`, `troca`, `celular`.
   - Grava a 1440×900; o celular a 390×844.
   - Injeta cursor e ondas de clique e esconde o badge do Next.
   - Rola com a roda do mouse e centraliza cada alvo antes de clicar.
   - `refeicao` e `troca` têm uma preparação (rolar até a grade e abrir o jantar de quinta, 17/12) antes da marca de início.
   - **`troca` altera dados de verdade:** abre a troca do último alimento e cancela, depois aplica a primeira sugestão da SOM no primeiro alimento. Nesta rodada ficou Frango → Peixe (salmão) no jantar de 17/12 da conta. Uma nova gravação vai trocar o Peixe.
   - `marcas.json` na pasta de saída guarda o início e o fim úteis de cada bruto.
5. Corte com o ffmpeg do Playwright (`-ss`/`-t`, `libvpx-vp9`). Cortes usados:

   | clipe    | -ss  | -t   |
   | -------- | ---- | ---- |
   | perfil   | 2.3  | 12.4 |
   | catalogo | 1.95 | 8.3  |
   | semana   | 2.7  | 9    |
   | refeicao | 3.4  | 6    |
   | troca    | 3.5  | 16.3 |
   | celular  | 2.7  | 10.5 |

   O clipe `semana` para antes de "Próxima semana", que ainda está vazia nessa conta. Se as durações mudarem, ajuste `vel` em `CLIPES`.

## Pendências e problemas conhecidos

- O `.docx` da documentação ainda cita o Roteador; o vídeo segue o código.
- A semana seguinte (21–27/12) da conta usada ainda não foi gerada; o app mostra o aviso para gerar.
- Os clipes `perfil` e `catalogo` são da primeira rodada (conta de teste); não foram regravados.
- O formato é `.webm`. Para `.mp4` é preciso instalar um ffmpeg completo, com permissão do usuário.
- A música é sintetizada. Se o usuário mandar um arquivo, toque-o no `pitch.html` com um `<audio>` sincronizado ao relógio (como `Musica.sincronizar`) e use-o no passo 4 no lugar da síntese.
- Nesta rodada a API (Docker) e o web-app já estavam rodando antes da sessão e ficaram como estavam.
- Nada desta pasta foi commitado.
