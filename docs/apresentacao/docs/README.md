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

| Slide | Assunto              | Tempo | Termina em |
| ----- | -------------------- | ----- | ---------- |
| 1     | Abertura             | 15 s  | 0:15       |
| 2     | Nas manchetes        | 15 s  | 0:30       |
| 3     | O Ratoqueiro         | 15 s  | 0:45       |
| 4     | A missão             | 15 s  | 1:00       |
| 5     | Problema             | 35 s  | 1:35       |
| 6     | Bem-estar            | 30 s  | 2:05       |
| 7     | Vídeo pitch          | 40 s  | 2:45       |
| 8     | Os três agentes      | 45 s  | 3:30       |
| 9     | Arquitetura          | 50 s  | 4:20       |
| 10    | Guardião             | 55 s  | 5:15       |
| 11    | Planejador           | 55 s  | 6:10       |
| 12    | Rede neural SOM      | 45 s  | 6:55       |
| 13    | Avaliador            | 50 s  | 7:45       |
| 14    | Base de conhecimento | 30 s  | 8:15       |
| 15    | MLOps e documentação | 15 s  | 8:30       |
| 16    | Encerramento         | 10 s  | 8:40       |
| 17    | Agradecimentos       | 15 s  | 8:55       |
| 18    | Por hoje é só        | 5 s   | 9:00       |
| 19    | Acompanhamentos      | 5 s   | 9:05       |
| 20    | Riscos               | 40 s  | 9:45       |
| 21    | Onde estamos         | 35 s  | 10:20      |
| 22    | Custos               | 20 s  | 10:40      |

Os slides 2 a 4 contam a história do Ratoqueiro, motoboy de Ratópolis e persona do público-alvo,
em estética de dossiê de vigilância. O slide 7 é o vídeo pitch (`videos/pitch-ratatouille.webm`), que toca sozinho ao entrar e para ao sair. Os slides 19 a 22 são de apoio ("Acompanhamentos"): ficam depois do fim e só entram se a banca
perguntar.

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

- Cozinha 3D da arquitetura (slide 9): `fonte/cozinha3d.js`, empacotada junto com
  `assets/ratinhos.js` pelo mesmo comando.
- Sopão do slide do problema (panela, caldo, legumes e mergulho): `fonte/caldeirao.js`, empacotado
  junto com `assets/ratinhos.js` pelo mesmo comando.
- História do Ratoqueiro (slides 2 a 4: moto, rua de Ratópolis, câmeras e comidas):
  `fonte/dossie.js`, empacotado junto com `assets/ratinhos.js` pelo mesmo comando. O Ratoqueiro em si
  é o traço `motoboy`, em `fonte/ratinhos.js`.
- Cozinha animada (abertura e encerramento): `assets/cozinha.js`. As imagens ficam embutidas em
  `assets/cozinha-dados.js`, gerado por `python apresentacao/fonte/cozinha.py` na raiz do repositório.
- Títulos da abertura, do encerramento e dos agradecimentos: curvas dentro de `index.html`, geradas por
  `python apresentacao/fonte/titulos.py` na raiz do repositório. Depois, rode o Prettier no arquivo.
- Letreiro do último slide: `assets/letreiro.svg`, gerado por
  `python apresentacao/fonte/letreiro.py` na raiz do repositório.

Com a preferência de movimento reduzido do sistema, os ratinhos ficam parados. Sem WebGL, aparece a
imagem do chef.
