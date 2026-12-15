# Apresentação do RatatouilleAI: instruções para agentes

Slides em HTML, CSS e JavaScript puros, para uma apresentação de 10 minutos. Leia antes o
[`README.md`](README.md): ele tem os controles, o roteiro com os tempos e os comandos de geração.
Aqui ficam as regras e armadilhas para quem vai editar. As regras gerais estão no
[`AGENTS.md`](../../AGENTS.md) da raiz.

## O que não pode quebrar

1. **Abrir com dois cliques, por `file://`, sem internet e sem servidor.** Nada de CDN, `fetch`,
   `import` ou `type="module"`. Imagem usada como textura WebGL precisa estar embutida em base64.
2. **Somar 600 segundos.** Ao criar um slide ou mudar um `data-tempo`, compense em outro e atualize
   a tabela do README.
3. **Um item em `CENAS` para cada slide, na mesma ordem.** Inserir, remover ou mover uma `<section>`
   exige a mesma mudança em `CENAS`, em `assets/deck.js`.
4. **Sem barra de ferramentas na tela.** Foi removida a pedido. A navegação é por setas, clique e
   teclado, com F11 para tela cheia.
5. **Pouco texto no slide.** São tópicos curtos; a explicação vai em `<aside class="fala">`, que só
   aparece na janela do apresentador.
6. **Não apresentar o que é plano como pronto.** Confira o código antes de mudar "Onde estamos". Não
   invente métricas, resultados nem validação clínica.

O visual foi aprovado. Mude só o que foi pedido e preserve os outros slides.

Os caminhos abaixo s?o relativos a `apresentacao/`. A raiz deve conter apenas `index.html`;
esta documenta??o e as instru??es ficam em `docs/`.

## Arquivos

| Arquivo                   | Papel                                             | Editar?                        |
| ------------------------- | ------------------------------------------------- | ------------------------------ |
| `index.html`              | Conteúdo, falas e tempos                          | Sim                            |
| `assets/estilo.css`       | Tokens, fundos, layout e animações                | Sim                            |
| `assets/deck.js`          | `CENAS`, navegação, abertura e apresentador       | Sim                            |
| `assets/cozinha.js`       | Shader que anima a foto da cozinha                | Sim                            |
| `fonte/ratinhos.js`       | Modelo, poses e movimento dos ratinhos (Three.js) | Sim, e gere o pacote de novo   |
| `assets/ratinhos.js`      | Pacote gerado                                     | Não                            |
| `assets/cozinha-dados.js` | Imagens embutidas, geradas por `fonte/cozinha.py` | Não                            |
| `assets/letreiro.svg`     | Frase final, gerada por `fonte/letreiro.py`       | Não                            |
| `assets/`                 | Cópias de arquivos do app                         | Troque a origem e copie depois |

## Como o palco funciona

- O palco tem 1920 x 1080 fixos e é ampliado por inteiro. Use `px` desse espaço; não crie media
  queries de largura.
- De trás para a frente: `#fundo` (cozinha, anéis e bancada), `#ratinhos` (canvas 3D) e o slide
  ativo. Texto sempre passa na frente dos ratinhos, então evite que um cruze o outro.
- `data-fundo` escolhe o cenário: `morim`, `papel`, `anil`, `barro`, `girassol`, `rosado`, `cozinha`,
  `aneis`, `sopa` ou `planta` (planta azul quadriculada, sem bancada). O texto deve usar `--fg` e `--fg2`, que acompanham o fundo.
- A bancada começa em y = 925. Nos slides com ela, termine o texto antes disso.
- Itens de lista, linhas de tabela, `.lide` e `.assina` já entram em sequência; não é preciso animar
  cada um.
- Slides de agente (08 a 11) seguem o layout `.agente`: `.selo`, `h2`, `ol.topicos` com
  `<li><strong>Verbo</strong><span>complemento</span></li>` (número automático, ou `data-marca`
  para trocar por símbolo), visual opcional (`.mapa-som`, `.pontos`) à direita e `.nota` em faixa.
  O ratinho fica em `x: 330` nesses slides.
- As letras gordas (`.letreiro`) são curvas geradas, reservadas à abertura, ao encerramento e aos
  agradecimentos. Ao mudar o texto, atualize também o `aria-label` do título.

### Ratinhos

Cada item de `CENAS` é uma lista de marcações. O mesmo `id` em slides seguidos faz o ratinho andar de
uma posição à outra; não repita um `id` no mesmo slide.

| Campo             | Efeito                                                                   |
| ----------------- | ------------------------------------------------------------------------ |
| `id`              | Personagem de `ELENCO`, em `fonte/ratinhos.js`                           |
| `x`, `s`, `z`     | Posição em px, escala e profundidade (maior fica mais perto)             |
| `rumo`            | Giro em radianos; 0 olha para a plateia                                  |
| `y`               | Altura dos pés em px, fora da bancada; desliga a sombra                  |
| `pose`            | Pose quando parado, de `POSES`                                           |
| `passeio`, `vel`  | Trecho `[de, até]` em que caminha e velocidade                           |
| `volta`           | Percurso contínuo: sai por um lado e entra pelo outro                    |
| `entra`, `atraso` | Entrada por `"esq"`, `"dir"` ou `"baixo"`; espera em segundos para subir |

Personagens: `chef`, `guardiao`, `planejador`, `avaliador`, `feira`, `garcom`, `livre`,
`fisico`, `cultural`, `personalizacao` (slide do bem-estar: halteres, chapéu de palha com cuia e tigela com coração) e
`mini`. A abertura usa a turma do grupo, um ratinho por pessoa: `loira`, `forte`, `careca`, `ondulada`,
`bone` e `topete`, com cabelo, óculos e roupa em `TRACOS`. Guardião, Planejador e Avaliador representam os agentes; não troque seus adereços.

### Ligações escondidas

- O fluxo ocupa dois slides `.fluxo` com fundo `planta`, sem ratinhos 3D (`CENAS` vazias). O rato
  visto de cima é SVG (`.rato`) e quem o move é `andarRato`, em `assets/deck.js`, pelo relógio; a sala e o
  apoio acendem quando o rato passa a menos de 120 px do `--y` deles. O corredor (`.trilha` e irmãos,
  em `index.html`) passa pelos centros das salas em x = 920 e só avança em y; os muros são sorteados
  em `assets/deck.js` com semente fixa, na faixa x 600 a 1240. Mudou o layout, ajuste tudo junto.
- Na abertura, `.abrindo` (posta por `abrir`, em `assets/deck.js`) toca a sequência e sai após 5,2 s; o
  `.foco` segue a `loira` por `aoAndar`. Os títulos da abertura, do encerramento e dos agradecimentos,
  entre marcadores em `index.html`, são gerados por `fonte/titulos.py`; não edite as curvas à mão.
- No último slide, o `clip-path` de `#ratinhos` repete o centro (960, 430) e o raio (300) do buraco
  dos anéis. Mude os dois juntos.
- Do primeiro para o segundo slide, `.mergulho` (posta por `mergulhar`, em `assets/deck.js`) segura o texto
  por 2,7 s enquanto `fonte/caldeirao.js` derruba a panela, empurra a turma para dentro e leva a
  câmera para cima. No slide `sopa`, a posição da turma vem de `BOIA`, nesse arquivo, e não de
  `CENAS`. Chegando por outro caminho, ou com pausa, a sopa já aparece pronta.
- O dado do slide 2 vem do release da Nexus sobre a pesquisa A.C.Camargo/Nexus (junho de 2026):
  "metade dos entrevistados" esbarra em barreiras, 29% no preço e 21% no tempo. Não arredonde nem
  troque a base sem conferir a fonte.
- O slide do Avaliador usa `.pontos`, preenchido por `assets/deck.js`. Os 60 pontos são ilustrativos, não
  dados reais.
- `assets/cozinha.js` e `.ramo` dependem do enquadramento de `cozinha.webp`. Trocar a foto exige rever
  ambos.

## Gerar o pacote 3D

Instale as ferramentas em uma pasta temporária, para não mexer nas dependências do monorepo:

```powershell
$tmp = "$env:TEMP\ratinhos-build"
npm install --prefix $tmp three@0.187.0 esbuild
$env:NODE_PATH = "$tmp\node_modules"
& "$tmp\node_modules\.bin\esbuild.cmd" apresentacao/fonte/ratinhos.js --bundle --minify --format=iife --global-name=Ratinhos --legal-comments=eof --outfile=apresentacao/assets/ratinhos.js
```

## Verificar antes de entregar

Não há testes automáticos desta pasta. Abra `index.html#N` no Chrome ou Edge, sendo `N` o número do
slide; no console, `deck.ir(n)` troca de slide contando a partir de 0.

- Capture o slide em 1920 x 1080 e olhe a imagem: nada cortado, coberto ou encostado na bancada.
  Espere uns 5 segundos, para as entradas terminarem.
- Vá e volte entre o slide alterado e os vizinhos.
- Confira o console sem erros e a animação perto de 60 quadros por segundo.
- Teste `P` (pausa) e a preferência de movimento reduzido: o conteúdo precisa aparecer inteiro, sem
  depender de animação. Animação contínua nova deve parar com `.pausado`.
- Se mexeu nos ratinhos ou na cozinha, teste sem WebGL: devem aparecer a imagem do chef e a foto.
- Na raiz, rode `pnpm exec prettier --check apresentacao`.

Ao mudar controles, tempos ou comandos, atualize o README. Ao mudar regras ou ligações, atualize este
arquivo.
