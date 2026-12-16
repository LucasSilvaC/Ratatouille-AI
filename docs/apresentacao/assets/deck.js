(() => {
  const palco = document.getElementById("palco");
  const slides = [...document.querySelectorAll(".slide")];
  const $ = (id) => document.getElementById(id);
  const reduzido = matchMedia("(prefers-reduced-motion: reduce)");
  const orador = document.querySelector(".orador");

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
    // História do Ratoqueiro: fonte/dossie.js posiciona moto, piloto e câmera (data-dossie).
    [],
    [],
    [],
    // Dentro do sopão, quem posiciona a turma é fonte/caldeirao.js; aqui só valem id e pose.
    ["topete", "ondulada", "loira", "forte", "bone", "careca", "ratoqueiro"].map((id, i) => ({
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
    // Vídeo pitch: tela cheia, sem ratinho.
    [],
    [
      { id: "guardiao", x: 420, s: 1.42, rumo: 0.22 },
      { id: "planejador", x: 960, s: 1.42 },
      { id: "avaliador", x: 1500, s: 1.42, rumo: -0.22 },
    ],
    // Arquitetura: a cozinha 3D posiciona os próprios ratinhos (fonte/cozinha3d.js).
    [],
    // Slides de agente (.agente): o ratinho fica sempre à esquerda, na mesma posição.
    [{ id: "guardiao", x: 330, s: 2.3, rumo: 0.4 }],
    [{ id: "planejador", x: 330, s: 2.3, rumo: 0.4 }],
    [{ id: "planejador", x: 330, s: 2.3, rumo: 0.4, pose: "acena" }],
    [{ id: "avaliador", x: 330, s: 2.3, rumo: 0.4 }],
    [
      // Passeiam por trás dos potes, cada um em uma prateleira (tábuas em estilo.css).
      { id: "pooh", x: 420, y: 423, s: 0.6, passeio: [140, 1780], vel: 1.3 },
      { id: "poohMini", x: 1300, y: 788, s: 0.5, passeio: [140, 1780], vel: 1.6 },
    ],
    // MLOps e documentação: metade métricas, metade QR code, sem ratinho.
    [],
    [
      // Mesma turma da abertura, centrada; "onda" é a ordem do pulo em cascata.
      { id: "topete", x: 378, s: 1.1, rumo: 0.2, onda: 0 },
      { id: "ondulada", x: 611, s: 1.1, z: -0.4, onda: 1 },
      { id: "loira", x: 844, s: 1.15, pose: "festa", z: 0.4, onda: 2 },
      { id: "forte", x: 1077, s: 1.15, onda: 3 },
      { id: "bone", x: 1310, s: 1.1, z: -0.4, onda: 4 },
      { id: "careca", x: 1543, s: 1.05, pose: "acena", rumo: -0.3, z: 0.4, onda: 5 },
    ],
    [
      // Mesma turma da abertura, pulando em onda como no encerramento.
      { id: "topete", x: 130, s: 0.92, rumo: 0.3, onda: 0 },
      { id: "ondulada", x: 400, s: 0.95, rumo: 0.2, onda: 1 },
      { id: "loira", x: 810, s: 0.95, rumo: 0.1, onda: 2 },
      { id: "forte", x: 1110, s: 0.95, pose: "festa", rumo: -0.1, onda: 3 },
      { id: "bone", x: 1510, s: 0.95, rumo: -0.2, onda: 4 },
      { id: "careca", x: 1790, s: 0.92, rumo: -0.3, onda: 5 },
    ],
    // Sai de dentro dos anéis; o recorte fica em estilo.css.
    [{ id: "livre", x: 960, y: 860, s: 2.3, pose: "acena", entra: "baixo", atraso: 1.1 }],
    // Acompanhamentos: o garçom serve as respostas auxiliares.
    [{ id: "garcom", x: 1460, s: 1.5, rumo: -0.25 }],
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
  ];

  let atual = -1;
  let ratos = null;
  let pausado = reduzido.matches;
  let inicio = null;
  let janela = null;
  let fases = [];

  const foco = document.querySelector(".foco");
  const aoAndar = (onde) => {
    if (palco.classList.contains("abrindo")) foco.style.setProperty("--x", `${onde("loira")}px`);
  };

  /* História: a mira do HTML segue a cabeça do Ratoqueiro projetada pela câmera da cena. */
  const aoMirar = (p) => {
    if (!p) return;
    palco.style.setProperty("--mx", `${p[0].toFixed(1)}px`);
    palco.style.setProperty("--my", `${p[1].toFixed(1)}px`);
  };

  try {
    ratos = Ratinhos.iniciar($("ratinhos"), { aoAndar, aoMirar });
  } catch (e) {
    console.warn("WebGL indisponível; usando a imagem do chef.", e);
    $("ratinhos").hidden = true;
    $("reserva").hidden = false;
  }

  /* Arquitetura: os rótulos acompanham as estações projetadas pela câmera da cozinha 3D;
     sem WebGL ficam nas posições escritas no HTML. */
  const ancoras = ratos?.ancoras();
  document.querySelectorAll("[data-ancora]").forEach((el) => {
    const p = ancoras?.[el.dataset.ancora];
    if (!p) return;
    el.style.setProperty("--x", `${p[0]}px`);
    el.style.setProperty("--y", `${p[1]}px`);
  });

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

  /* Do último slide da história para o sopão, a câmera empurra o Ratoqueiro e a turma para dentro. */
  let fimMergulho;
  function encerrarMergulho() {
    clearTimeout(fimMergulho);
    palco.classList.remove("mergulho");
  }
  function mergulhar(de, n, imediato) {
    encerrarMergulho();
    const sopa = slides[n].dataset.fundo === "sopa";
    const toca = sopa && de === n - 1 && ratos && !pausado && !imediato;
    ratos?.sopa(sopa ? (toca ? "mergulho" : "pronto") : null);
    if (!toca) return;
    palco.classList.add("mergulho");
    fimMergulho = setTimeout(encerrarMergulho, 4600);
  }

  /* Vídeo pitch: toca do começo ao entrar no slide e para ao sair. */
  function tocarVideo() {
    document.querySelectorAll(".slide video").forEach((v) => {
      if (v.closest(".slide") === slides[atual]) {
        v.currentTime = 0;
        v.play().catch(() => {});
      } else v.pause();
    });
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
    // Número e rosto de quem fala, só nos slides marcados com data-orador.
    const quem = slides[n].dataset.orador;
    orador.hidden = !quem;
    if (quem) {
      orador.querySelector("use").setAttribute("href", `#rato-${quem}`);
      orador.querySelector("span").textContent = n + 1;
    }
    history.replaceState(null, "", `#${n + 1}`);
    // A cozinha vem antes da cena: ao sair dela, quem estava lá some e o slide seguinte entra limpo.
    ratos?.cozinha(slides[n].classList.contains("arquitetura"), imediato);
    ratos?.dossie(slides[n].dataset.dossie ?? null, imediato);
    ratos?.cena(CENAS[n], imediato || slides[n].dataset.fundo === "sopa");
    if (n === 0) abrir();
    else encerrarAbertura();
    rodarCozinha();
    if (slides[n].classList.contains("avaliador")) tocarPontos();
    tocarVideo();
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
