(() => {
  const palco = document.getElementById("palco");
  const slides = [...document.querySelectorAll(".slide")];
  const $ = (id) => document.getElementById(id);
  const reduzido = matchMedia("(prefers-reduced-motion: reduce)");

  /* Marcação dos ratinhos, um item por slide. x em px do palco; s = escala; rumo em radianos
     (0 olha para a plateia); passeio = trecho em que ele fica andando; y = apoio fora da bancada. */
  const CENAS = [
    [
      // Pirâmide 2 + 2 + 2: o par do fundo no centro e o da frente nas pontas, sem ninguém coberto.
      { id: "topete", x: 230, s: 1.15, z: 0.4, rumo: 0.22 },
      { id: "ondulada", x: 490, s: 1.25, z: -1.8, rumo: 0.14 },
      { id: "loira", x: 770, s: 1.4, z: -4, rumo: 0.05, entra: "esq" },
      { id: "forte", x: 1150, s: 1.4, z: -4, rumo: -0.05 },
      { id: "bone", x: 1430, s: 1.25, z: -1.8, rumo: -0.14 },
      { id: "careca", x: 1690, s: 1.15, z: 0.4, rumo: -0.22 },
    ],
    // Dentro do sopão, quem posiciona a turma é fonte/caldeirao.js; aqui só valem id e pose.
    ["topete", "ondulada", "loira", "forte", "bone", "careca"].map((id, i) => ({
      id,
      x: 960,
      pose: i % 2 ? "festa" : "acena",
    })),
    [
      // Cada ratinho encena o lado do bem-estar acima dele.
      { id: "fisico", x: 373, s: 1.2, rumo: 0.2 },
      { id: "cultural", x: 960, s: 1.2 },
      { id: "personalizacao", x: 1547, s: 1.2, rumo: -0.2 },
    ],
    [
      { id: "garcom", x: 1490, s: 0.82, z: 0.4, passeio: [1080, 1780] },
      { id: "feira", x: 300, s: 0.82, passeio: [140, 860] },
    ],
    [
      { id: "guardiao", x: 420, s: 1.42, rumo: 0.22 },
      { id: "planejador", x: 960, s: 1.42 },
      { id: "avaliador", x: 1500, s: 1.42, rumo: -0.22 },
    ],
    // Fluxo em planta (dois slides): o rato visto de cima é SVG, movido por deck.js.
    [],
    [],
    // Slides de agente (.agente): o ratinho fica sempre à esquerda, na mesma posição.
    [{ id: "guardiao", x: 330, s: 2.3, rumo: 0.4 }],
    [{ id: "planejador", x: 330, s: 2.3, rumo: 0.4 }],
    [{ id: "planejador", x: 330, s: 2.3, rumo: 0.4, pose: "acena" }],
    [{ id: "avaliador", x: 330, s: 2.3, rumo: 0.4 }],
    [
      { id: "pooh", x: 260, s: 0.95, rumo: 0.3 },
      { id: "poohMini", x: 1300, s: 0.7, passeio: [200, 1750] },
    ],
    [
      { id: "guardiao", x: 420, s: 0.78, passeio: [160, 900], vel: 1.2 },
      { id: "livre", x: 1350, s: 0.7, passeio: [1000, 1780], vel: 1.9 },
    ],
    [
      { id: "chef", x: 373, s: 0.82, rumo: 0.2 },
      { id: "planejador", x: 960, s: 0.82 },
      { id: "avaliador", x: 1540, s: 0.82, rumo: -0.2 },
    ],
    // Custos: só números, sem ratinho.
    [],
    [
      // Mesma turma da abertura.
      { id: "topete", x: 590, s: 1.1, rumo: 0.2 },
      { id: "ondulada", x: 823, s: 1.1, z: -0.4 },
      { id: "loira", x: 1056, s: 1.15, pose: "festa", z: 0.4 },
      { id: "forte", x: 1289, s: 1.15 },
      { id: "bone", x: 1522, s: 1.1, z: -0.4 },
      { id: "careca", x: 1755, s: 1.05, pose: "acena", rumo: -0.3, z: 0.4 },
    ],
    [
      // Mesma turma da abertura.
      { id: "topete", x: 130, s: 0.92, rumo: 0.3 },
      { id: "ondulada", x: 400, s: 0.95, rumo: 0.2 },
      { id: "loira", x: 810, s: 0.95, rumo: 0.1 },
      { id: "forte", x: 1110, s: 0.95, pose: "festa", rumo: -0.1 },
      { id: "bone", x: 1510, s: 0.95, rumo: -0.2 },
      { id: "careca", x: 1790, s: 0.92, rumo: -0.3 },
    ],
    // Sai de dentro dos anéis; o recorte fica em estilo.css.
    [{ id: "livre", x: 960, y: 860, s: 2.3, pose: "acena", entra: "baixo", atraso: 1.1 }],
  ];

  let atual = -1;
  let ratos = null;
  let pausado = reduzido.matches;
  let inicio = null;
  let janela = null;
  let fases = [];

  /* Fluxo em planta: em cada slide .fluxo, um labirinto vertical com muros sorteados (semente
     fixa) e um rato visto de cima que desce pela faixa da direita, acendendo a sala ao lado. */
  const foco = document.querySelector(".foco");
  const plantas = [...document.querySelectorAll(".fluxo")].map((slide, k) => {
    const mapa = slide.querySelector(".mapa");
    const L = 40,
      C = 16,
      R = 27,
      X0 = 600,
      Y0 = 0;
    let semente = 7 + k * 31;
    const sorte = () => (semente = (semente * 16807) % 2147483647) / 2147483647;
    const visto = new Set(["0,0"]);
    const aberto = new Set();
    const pilha = [[0, 0]];
    while (pilha.length) {
      const [c, r] = pilha.at(-1);
      const viz = [
        [1, 0],
        [-1, 0],
        [0, 1],
        [0, -1],
      ]
        .map(([dc, dr]) => [c + dc, r + dr])
        .filter(([a, b]) => a >= 0 && b >= 0 && a < C && b < R && !visto.has(`${a},${b}`));
      if (!viz.length) {
        pilha.pop();
        continue;
      }
      const [a, b] = viz[Math.floor(sorte() * viz.length)];
      visto.add(`${a},${b}`);
      aberto.add([Math.min(c, a), Math.min(r, b), a !== c ? "d" : "b"].join());
      pilha.push([a, b]);
    }
    let d = `M${X0} ${Y0}v${R * L}M${X0 + C * L} ${Y0}v${R * L}`;
    for (let c = 0; c < C; c++)
      for (let r = 0; r < R; r++) {
        const x = X0 + c * L,
          y = Y0 + r * L;
        if (c < C - 1 && !aberto.has(`${c},${r},d`)) d += `M${x + L} ${y}v${L}`;
        if (r < R - 1 && !aberto.has(`${c},${r},b`)) d += `M${x} ${y + L}h${L}`;
      }
    mapa.querySelector(".muros").setAttribute("d", d);
    const trilha = mapa.querySelector(".trilha");
    const fim = trilha.getPointAtLength(trilha.getTotalLength()).y;
    return {
      slide,
      mapa,
      trilha,
      cabeca: mapa.querySelector(".cabeca"),
      rato: slide.querySelector(".rato"),
      nos: [...slide.querySelectorAll("li")],
      apoios: [...slide.querySelectorAll(".apoio")],
      // y do centro do rato: entra por cima; no último slide para no fim do corredor.
      de: -140,
      ate: k === 0 ? 1220 : Math.min(fim, 1080) - 20,
      medidas: null,
    };
  });
  const posicionar = (pl, y) => {
    pl.rato.style.setProperty("--ry", `${y - 98}px`);
    pl.nos.forEach((no) => {
      const ny = parseFloat(no.style.getPropertyValue("--y"));
      no.classList.toggle("aqui", Math.abs(y - ny) < 120);
      no.classList.toggle("feito", y - ny >= 120);
    });
    let liga = false;
    pl.apoios.forEach((ap) => {
      const on = Math.abs(y - parseFloat(ap.style.getPropertyValue("--y"))) < 120;
      ap.classList.toggle("liga", on);
      liga ||= on;
    });
    pl.mapa.classList.toggle("consulta", liga);
    if (!pl.medidas) {
      const total = pl.trilha.getTotalLength();
      pl.medidas = [];
      for (let l = 0; l <= total; l += 4) pl.medidas.push([pl.trilha.getPointAtLength(l).y, l]);
      pl.medidas.push([Infinity, total]);
    }
    let feito = 0;
    for (const [py, l] of pl.medidas) if (py <= y) feito = l;
    pl.trilha.style.strokeDasharray = `${feito} 99999`;
    const p = pl.trilha.getPointAtLength(feito);
    pl.cabeca.setAttribute("cx", p.x);
    pl.cabeca.setAttribute("cy", p.y);
    pl.cabeca.style.opacity = feito > 0 ? 1 : 0;
  };
  let passeio = null;
  const VEL = 105; // px por segundo
  function andarRato() {
    cancelAnimationFrame(passeio?.quadro);
    const pl = plantas.find((p) => p.slide === slides[atual]);
    if (!pl) return (passeio = null);
    if (pausado) {
      posicionar(pl, pl === plantas.at(-1) ? pl.ate : 1000);
      return (passeio = null);
    }
    // Pelo relógio, e não por quadro: o rato chega na hora mesmo com a tela engasgando.
    const curso = (pl.ate - pl.de) / VEL + (pl === plantas.at(-1) ? 2.5 : 0);
    const t0 = performance.now();
    const passo = (agora) => {
      const t = ((agora - t0) / 1000) % curso;
      posicionar(pl, Math.min(pl.ate, pl.de + VEL * t));
      passeio.quadro = requestAnimationFrame(passo);
    };
    passeio = { quadro: requestAnimationFrame(passo) };
  }
  const aoAndar = (onde) => {
    if (palco.classList.contains("abrindo")) foco.style.setProperty("--x", `${onde("loira")}px`);
  };

  try {
    ratos = Ratinhos.iniciar($("ratinhos"), { aoAndar });
  } catch (e) {
    console.warn("WebGL indisponível; usando a imagem do chef.", e);
    $("ratinhos").hidden = true;
    $("reserva").hidden = false;
  }

  let cozinha = null;
  const rodarCozinha = () => {
    palco.classList.toggle("pausado", pausado);
    cozinha?.rodar(!pausado && slides[atual].dataset.fundo === "cozinha");
  };
  Cozinha.iniciar($("cozinha"))
    .then((c) => {
      cozinha = c;
      rodarCozinha();
    })
    .catch((e) => console.warn("Cozinha sem animação; usando a foto.", e));

  /* Avaliador: 60 combinações ilustrativas viram as refeições de uma semana. */
  const pontos = document.querySelector(".pontos");
  const semana = [3, 13, 21, 30, 36, 48, 55];
  for (let n = 0; n < 60; n++) {
    const i = document.createElement("i");
    i.style.setProperty("--n", n);
    if (semana.includes(n)) i.className = n === 36 ? "boa foi" : "boa";
    else if ((n * 37) % 11 < 3) i.className = "veto";
    else if ((n * 23) % 7 < 3) i.className = "baixa";
    pontos.append(i);
  }
  const tocarPontos = () => {
    fases.forEach(clearTimeout);
    pontos.dataset.fase = reduzido.matches ? 4 : 0;
    fases = reduzido.matches
      ? []
      : [1, 2, 3, 4].map((f) => setTimeout(() => (pontos.dataset.fase = f), 600 + f * 1500));
  };

  document
    .querySelectorAll(".slide :is(dl, ul, ol, tbody)")
    .forEach((g) => [...g.children].forEach((e, i) => e.style.setProperty("--i", i)));

  /* Abertura: o foco de luz acompanha o chef e se abre; sem movimento, o slide já nasce pronto. */
  let fimAbertura;
  function encerrarAbertura() {
    clearTimeout(fimAbertura);
    palco.classList.remove("abrindo");
  }
  function abrir() {
    encerrarAbertura();
    if (pausado || !ratos) return;
    void palco.offsetWidth; // reinicia as animações
    palco.classList.add("abrindo");
    ratos.cena([], true);
    ratos.cena(CENAS[0]);
    fimAbertura = setTimeout(encerrarAbertura, 5200);
  }

  /* Do primeiro para o segundo slide, a câmera empurra a turma para o sopão. */
  let fimMergulho;
  function encerrarMergulho() {
    clearTimeout(fimMergulho);
    palco.classList.remove("mergulho");
  }
  function mergulhar(de, n, imediato) {
    encerrarMergulho();
    const sopa = slides[n].dataset.fundo === "sopa";
    const toca = sopa && de === 0 && ratos && !pausado && !imediato;
    ratos?.sopa(sopa ? (toca ? "mergulho" : "pronto") : null);
    if (!toca) return;
    palco.classList.add("mergulho");
    fimMergulho = setTimeout(encerrarMergulho, 4600);
  }

  function ir(n, imediato = false) {
    n = Math.max(0, Math.min(slides.length - 1, n));
    if (n === atual) return;
    mergulhar(atual, n, imediato);
    atual = n;
    slides.forEach((s, i) => {
      s.classList.toggle("ativo", i === n);
      s.inert = i !== n;
    });
    palco.dataset.fundo = slides[n].dataset.fundo;
    history.replaceState(null, "", `#${n + 1}`);
    ratos?.cena(CENAS[n], imediato || slides[n].dataset.fundo === "sopa");
    if (n === 0) abrir();
    else encerrarAbertura();
    rodarCozinha();
    andarRato();
    if (slides[n].classList.contains("avaliador")) tocarPontos();
    if (n > 0) inicio ??= Date.now() - tempos[0] * 1000;
    atualizarNotas();
  }

  function pausar(p) {
    pausado = p;
    if (p) {
      encerrarAbertura();
      encerrarMergulho();
    }
    ratos?.pausar(p);
    if (slides[atual].dataset.fundo === "sopa") ratos?.sopa("pronto");
    ratos?.cena(CENAS[atual], p);
    rodarCozinha();
    andarRato();
  }

  /* ---------- janela do apresentador ---------- */
  const mmss = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
  const tempos = slides.map((s) => Number(s.dataset.tempo));
  const ate = (n) => tempos.slice(0, n).reduce((a, b) => a + b, 0);
  function abrirNotas() {
    janela = window.open("", "apresentador", "width=900,height=640");
    if (!janela) return;
    janela.document.title = "Apresentador · RatatouilleAI";
    janela.document.body.innerHTML = `<style>
      body{margin:0;padding:36px 44px;background:#1f1b16;color:#fffcf6;font:24px/1.55 system-ui,sans-serif}
      header{display:flex;justify-content:space-between;align-items:baseline;gap:24px;color:#dccfb3;font-size:20px}
      #r{font-size:56px;font-weight:700;color:#fffcf6;font-variant-numeric:tabular-nums}
      h1{font-size:34px;margin:16px 0 12px} footer{margin-top:28px;color:#dccfb3;font-size:19px}</style>
      <header><span id="r">0:00</span><span id="m"></span></header>
      <h1 id="t"></h1><p id="f"></p><footer id="p"></footer>`;
    janela.document.onkeydown = teclas;
    atualizarNotas();
  }
  function atualizarNotas() {
    if (!janela || janela.closed) return;
    const d = (id) => janela.document.getElementById(id);
    const s = slides[atual];
    d("t").textContent = `${atual + 1}. ${s.dataset.nome}`;
    d("f").textContent = s.querySelector(".fala").textContent.replace(/\s+/g, " ").trim();
    d("m").textContent = `Este slide: ${tempos[atual]} s. Terminar até ${mmss(ate(atual + 1))}`;
    d("p").textContent = slides[atual + 1]
      ? `A seguir: ${slides[atual + 1].dataset.nome}`
      : "Último slide";
  }
  setInterval(() => {
    if (!janela || janela.closed) return;
    janela.document.getElementById("r").textContent = inicio
      ? mmss((Date.now() - inicio) / 1000)
      : "0:00";
  }, 500);

  /* ---------- entrada ---------- */
  const cheia = () =>
    document.fullscreenElement
      ? document.exitFullscreen()
      : document.documentElement.requestFullscreen();
  const avancar = () => ir(atual + 1);
  const voltar = () => ir(atual - 1);
  const ATALHOS = {
    ArrowRight: avancar,
    PageDown: avancar,
    Enter: avancar,
    " ": avancar,
    ArrowLeft: voltar,
    PageUp: voltar,
    Home: () => (atual === 0 ? abrir() : ir(0)),
    End: () => ir(slides.length - 1),
    f: cheia,
    n: abrirNotas,
    p: () => pausar(!pausado),
    r: () => (inicio = Date.now()),
  };
  function teclas(e) {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const acao = ATALHOS[e.key.length === 1 ? e.key.toLowerCase() : e.key];
    if (!acao) return;
    e.preventDefault();
    acao();
  }
  addEventListener("keydown", teclas);
  palco.addEventListener("click", (e) => {
    if (e.clientX < innerWidth * 0.25) voltar();
    else avancar();
  });
  const doEndereco = () => (parseInt(location.hash.slice(1), 10) || 1) - 1;
  addEventListener("hashchange", () => ir(doEndereco()));
  let some;
  addEventListener("pointermove", () => {
    document.body.classList.add("mexeu");
    clearTimeout(some);
    some = setTimeout(() => document.body.classList.remove("mexeu"), 2200);
  });

  function ajustar() {
    const k = Math.min(innerWidth / 1920, innerHeight / 1080);
    palco.style.setProperty("--escala", k);
    ratos?.tamanho(k);
  }
  addEventListener("resize", ajustar);
  ajustar();
  ir(doEndereco());
  pausar(pausado);
  reduzido.addEventListener("change", () => pausar(reduzido.matches));
  window.deck = { ir, info: () => ratos?.info() };
})();
