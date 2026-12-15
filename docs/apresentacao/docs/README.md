# Apresentação do RatatouilleAI

Slides em HTML para uma apresentação de 10 minutos, com os ratinhos de massinha em 3D.
Abra [`index.html`](../index.html) no Chrome ou Edge com dois cliques. Funciona sem internet e sem
servidor; para levar a outro computador, copie a pasta inteira.

## Organiza??o

A raiz cont?m apenas `index.html`, para facilitar a abertura. Os caminhos abaixo s?o relativos a `apresentacao/`:

- `assets/`: estilos, scripts, imagens e fontes usados pelos slides.
- `docs/`: documenta??o, instru??es para agentes e documento original da entrega.
- `fonte/`: fontes dos modelos 3D, geradores e seus manifestos de depend?ncias.
- `videos/`: pitch, trilha e clipes.

As instru??es de manuten??o est?o em [`AGENTS.md`](AGENTS.md).
Execute os comandos de gera??o abaixo na raiz do reposit?rio.

## Controles

| Tecla                                  | Ação                                                     |
| -------------------------------------- | -------------------------------------------------------- |
| `→`, espaço, clique                    | Próximo slide                                            |
| `←`, clique no quarto esquerdo da tela | Slide anterior                                           |
| `F11` ou `F`                           | Tela cheia                                               |
| `N`                                    | Janela do apresentador: fala, cronômetro e próximo slide |
| `P`                                    | Pausa ou solta os ratinhos                               |
| `R`                                    | Zera o cronômetro                                        |
| `Home`, `End`                          | Primeiro e último slide                                  |
| `Home`, já na abertura                 | Repete a animação de abertura                            |

Passadores de slide (Page Up e Page Down) também funcionam. O cronômetro começa no primeiro avanço,
já contando o tempo previsto da abertura.

## Roteiro

A fala sugerida de cada slide está na janela do apresentador e em `<aside class="fala">` no HTML.

| Slide | Assunto                | Tempo | Termina em |
| ----- | ---------------------- | ----- | ---------- |
| 1     | Abertura               | 20 s  | 0:20       |
| 2     | Problema               | 50 s  | 1:10       |
| 3     | Bem-estar              | 35 s  | 1:45       |
| 4     | Hipótese               | 45 s  | 2:30       |
| 5     | Os três agentes        | 45 s  | 3:15       |
| 6     | Fluxo da solução (1/2) | 30 s  | 3:45       |
| 7     | Fluxo da solução (2/2) | 25 s  | 4:10       |
| 8     | Guardião               | 55 s  | 5:05       |
| 9     | Planejador             | 55 s  | 6:00       |
| 10    | Avaliador              | 60 s  | 7:00       |
| 11    | Base de conhecimento   | 40 s  | 7:40       |
| 12    | Riscos                 | 40 s  | 8:20       |
| 13    | Onde estamos           | 35 s  | 8:55       |
| 14    | Encerramento           | 10 s  | 9:05       |
| 15    | Agradecimentos         | 15 s  | 9:20       |
| 16    | Por hoje é só          | 5 s   | 9:25       |

O conteúdo vem da "Entrega 2 - CNV - Documentação da Solução Multiagente". O slide "Onde estamos"
combina esse documento com o código do repositório; revise-o antes de apresentar.

## Editar

- Texto, fala e tempo (`data-tempo`): `index.html`.
- Posição, tamanho e passeio dos ratinhos: lista `CENAS` em `assets/deck.js`, um item por slide.
- Cores e layout: `assets/estilo.css`, com os tokens de `apps/web/src/app/globals.css`.
- Modelo 3D: `fonte/ratinhos.js`. Depois de mudar, gere `assets/ratinhos.js` de novo em uma pasta com
  `three@0.187.0` e `esbuild` instalados:

```powershell
npx esbuild apresentacao/fonte/ratinhos.js --bundle --minify --format=iife --global-name=Ratinhos --legal-comments=eof --outfile=apresentacao/assets/ratinhos.js
```

- Sopão do segundo slide (panela, caldo, legumes e mergulho): `fonte/caldeirao.js`, empacotado
  junto com `assets/ratinhos.js` pelo mesmo comando.
- Cozinha animada (abertura e encerramento): `assets/cozinha.js`. As imagens ficam embutidas em
  `assets/cozinha-dados.js`, gerado por `python apresentacao/fonte/cozinha.py` na raiz do repositório.
- Títulos da abertura, do encerramento e dos agradecimentos: curvas dentro de `index.html`, geradas por
  `python apresentacao/fonte/titulos.py` na raiz do repositório. Depois, rode o Prettier no arquivo.
- Letreiro do último slide: `assets/letreiro.svg`, gerado por
  `python apresentacao/fonte/letreiro.py` na raiz do repositório.

Com a preferência de movimento reduzido do sistema, os ratinhos ficam parados. Sem WebGL, aparece a
imagem do chef.
