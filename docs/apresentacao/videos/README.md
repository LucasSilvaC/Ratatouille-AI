# Vídeo pitch

Vídeo de 40 s, 1920×1080, no formato de "launch video". As telas são clipes reais do `apps/web` (cursor, cliques, digitação e rolagem). Os ratinhos são os mesmos de massinha em 3D da apresentação (`../assets/ratinhos.js`), só o elenco genérico: chef, feira, garçom, Guardião, Planejador e Avaliador.

| Arquivo                  | Papel                                                                                                 |
| ------------------------ | ----------------------------------------------------------------------------------------------------- |
| `pitch.html`             | O vídeo em si. Abre com dois cliques, offline. Espaço pausa, R reinicia, ←/→ avançam 2 s              |
| `musica.js`              | Trilha lofi "francesa" (acordeão musette, violão manouche, Rhodes), sintetizada em Web Audio, 120 BPM |
| `clipes/*.webm`          | Gravações reais do web-app (Playwright, conta local com planejamento), já cortadas                    |
| `pitch-ratatouille.webm` | Render final, quadro a quadro, 30 fps (gerado, não editar)                                            |

## Roteiro

| Tempo   | Cena                                                                                                            |
| ------- | --------------------------------------------------------------------------------------------------------------- |
| 0–2,5 s | Chef 3D mexendo a panela; o nome se monta letra a letra                                                         |
| 2,5–5 s | "O que eu como hoje?" e quatro tópicos: Sem grana, Sem tempo, Sem culpa, Sem terrorismo                         |
| 5–12 s  | Clipe real do perfil: marca Lactose, Hipertensão e Doença renal; o Guardião bloqueia ("Restrição é regra.")     |
| 12–15 s | "Equipe de cozinha": Guardião, Planejador, Avaliador e Rede neural, uma palavra por card                        |
| 15–19 s | "Mise en place": clipe real do catálogo (busca "feijão", cartões) e o contador 5.668 ingredientes               |
| 19–24 s | "Saiu do forno": semana real planejada no desktop (filtros) e no celular (abre um dia)                          |
| 24–27 s | "Prova do chef": clique numa refeição da grade e os alimentos do dia                                            |
| 27–36 s | "Troca no cardápio": abre a troca da Pera e cancela; troca Frango por Peixe com a sugestão da rede neural (SOM) |
| 36–40 s | Fechamento com os ratinhos, o slogan e o aviso de saúde                                                         |

Os agentes seguem o código atual: o Guardião (`packages/agents/agent-guardiao`) e o Planejador (`packages/agents/agent-planejador`), que tem o papel de Avaliador (`avaliador_opcoes`) e a troca por mapa auto-organizável (`substituicao_som`). O Roteador da documentação antiga não existe mais e saiu do vídeo.

## Trilha

A 120 BPM, cada tempo dura 0,5 s, então todos os cortes (2,5; 5; 12; 15; 19; 24; 27; 36 s) caem na batida; cada corte tem um whoosh antes e um prato. No `pitch.html` a música começa no primeiro clique ou tecla (regra de autoplay do navegador) e segue o relógio da página. No `.webm`, a trilha foi renderizada com `OfflineAudioContext`, codificada em Opus pelo `MediaRecorder` do Chromium e juntada ao vídeo com `ffmpeg -c copy` (o ffmpeg do Playwright não codifica áudio).

## Parâmetros da página

- `?gravar`: esconde a ajuda de teclado e para no último quadro.
- `?quadro`: relógio virtual. Nada anda sozinho; `window.passo(t)` posiciona o tempo `t`, inclusive os ratinhos 3D e os clipes, para tirar um print por quadro.

## Como gerar de novo

1. Clipes: suba a API (`pnpm infra:api`) e o web-app (`pnpm dev`), entre com uma conta de teste e grave cada fluxo com o `recordVideo` do Playwright a 1440×900 (celular a 390×844), com um cursor desenhado por script e rolagem pela roda do mouse. Corte com o ffmpeg do Playwright (`libvpx-vp9`).
2. Vídeo: abra `pitch.html?gravar&quadro` no Chromium com WebGL (`--use-angle=swiftshader --enable-unsafe-swiftshader`), chame `passo(q / 30)` para cada quadro de 0 a 1199, tire um print de cada um e junte os PNGs a 30 fps com `libvpx-vp9`.

A gravação em tempo real perde quadros no WebGL por software; por isso o render é quadro a quadro.

Os clipes `semana`, `celular`, `refeicao` e `troca` usam uma conta local que já tem a semana planejada. A troca do clipe é real e ficou salva nessa conta (jantar de 17/12: Frango → Peixe). A "Próxima semana" dessa conta ainda está vazia, por isso o clipe da semana para antes dela.
