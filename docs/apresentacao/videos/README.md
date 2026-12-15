# Vídeo pitch

Vídeo de 30 s, 1920×1080, no formato de "launch video". As telas são clipes reais do `apps/web` (cursor, cliques, digitação e rolagem). Os ratinhos são os mesmos de massinha em 3D da apresentação (`../assets/ratinhos.js`), só o elenco genérico: chef, feira, garçom, Guardião, Roteador, Planejador e Avaliador.

| Arquivo                  | Papel                                                                                                 |
| ------------------------ | ----------------------------------------------------------------------------------------------------- |
| `pitch.html`             | O vídeo em si. Abre com dois cliques, offline. Espaço pausa, R reinicia, ←/→ avançam 2 s              |
| `musica.js`              | Trilha lofi "francesa" (acordeão musette, violão manouche, Rhodes), sintetizada em Web Audio, 120 BPM |
| `clipes/*.webm`          | Gravações reais do web-app (Playwright, conta de teste local), já cortadas                            |
| `pitch-ratatouille.webm` | Render final, quadro a quadro, 30 fps (gerado, não editar)                                            |

## Roteiro

| Tempo       | Cena                                                                                                                |
| ----------- | ------------------------------------------------------------------------------------------------------------------- |
| 0–2,5 s     | Chef 3D mexendo a panela; o nome se monta letra a letra                                                             |
| 2,5–5,5 s   | "O que eu como hoje?", as dores da pesquisa e o ratinho da feira passeando                                          |
| 5,5–13,5 s  | Clipe real do perfil: digita o nome, rola, marca Lactose, Hipertensão e Doença renal; o Guardião bloqueia a geração |
| 13,5–17,5 s | A brigada da documentação: Guardião, Roteador, Planejador e Avaliador                                               |
| 17,5–22,5 s | Clipe real do catálogo: busca "feijão", troca para cartões e rola (5.668 ingredientes)                              |
| 22,5–27,5 s | Clipes reais da semana: filtros, troca de semana no desktop e rolagem no celular                                    |
| 27,5–30 s   | Fechamento com os ratinhos, o slogan e o aviso de saúde                                                             |

## Trilha

A 120 BPM, cada tempo dura 0,5 s, então todos os cortes caem na batida; cada corte tem um whoosh antes e um prato. No `pitch.html` a música começa no primeiro clique ou tecla (regra de autoplay do navegador) e segue o relógio da página. No `.webm`, a trilha foi renderizada com `OfflineAudioContext`, codificada em Opus pelo `MediaRecorder` do Chromium e juntada ao vídeo com `ffmpeg -c copy` (o ffmpeg do Playwright não codifica áudio).

## Parâmetros da página

- `?gravar`: esconde a ajuda de teclado e para no último quadro.
- `?quadro`: relógio virtual. Nada anda sozinho; `window.passo(t)` posiciona o tempo `t`, inclusive os ratinhos 3D e os clipes, para tirar um print por quadro.

## Como gerar de novo

1. Clipes: suba a API (`pnpm infra:api`) e o web-app (`pnpm dev`), entre com uma conta de teste e grave cada fluxo com o `recordVideo` do Playwright a 1440×900 (celular a 390×844), com um cursor desenhado por script e rolagem pela roda do mouse. Corte com o ffmpeg do Playwright (`libvpx-vp9`).
2. Vídeo: abra `pitch.html?gravar&quadro` no Chromium com WebGL (`--use-angle=swiftshader --enable-unsafe-swiftshader`), chame `passo(q / 30)` para cada quadro de 0 a 899, tire um print de cada um e junte os PNGs a 30 fps com `libvpx-vp9`.

A gravação em tempo real perde quadros no WebGL por software; por isso o render é quadro a quadro.

O cardápio da semana gerado não aparece porque, nesta branch, a API respondeu 500 ao salvar o perfil. O calendário mostra o estado vazio real.
