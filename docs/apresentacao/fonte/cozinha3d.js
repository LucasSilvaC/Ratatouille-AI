// Arquitetura (slide 5): uma cozinha vista do alto, como num jogo de cozinha, montada sobre um
// contêiner do Docker. Os ratinhos verdes de ratinhos.js trabalham nas bancadas e o garçom leva o
// pedido do cliente até o Avaliador e volta com o prato. Empacotado junto com ratinhos.js.
import {
  BoxGeometry,
  CanvasTexture,
  CapsuleGeometry,
  ConeGeometry,
  CylinderGeometry,
  ExtrudeGeometry,
  Group,
  MeshStandardMaterial,
  PlaneGeometry,
  RepeatWrapping,
  Shape,
  ShapeGeometry,
  SphereGeometry,
  SRGBColorSpace,
  TorusGeometry,
  Vector2,
  Vector3,
} from "three";

// Coordenadas da cozinha: x como no palco (1 = 100 px), z negativo para o fundo, chão em y = 0.
const BORDA = { x0: 1.6, x1: 18.2, z0: -6.6, z1: 2.7 };
const BASE = 1.2; // altura do contêiner que sustenta a cozinha
const FUNDO = -4.3; // linha das bancadas
const FRENTE = 1.35; // linha da despensa
const IDA = -2.45,
  VOLTA = -1.45; // faixas do pedido e do cardápio
const X = { web: 3.9, api: 6.7, guardiao: 9.5, planejador: 12.3, avaliador: 15.1 };

// Câmera alta e inclinada, olhando o centro da cozinha.
const MIRA = new Vector3(9.6, -0.4, -3.55);
const OLHO = new Vector3(9.6, 25.6, 17.9);
const VOO = 1.4; // segundos da câmera até a cozinha

const limita = (x) => Math.max(0, Math.min(1, x));
const suave = (x) => ((x = limita(x)), x * x * x * (x * (x * 6 - 15) + 10));

function textura(desenho, n = 256) {
  const c = document.createElement("canvas");
  c.width = c.height = n;
  desenho(c.getContext("2d"), n);
  const t = new CanvasTexture(c);
  t.colorSpace = SRGBColorSpace;
  t.wrapS = t.wrapT = RepeatWrapping;
  t.anisotropy = 4;
  return t;
}
const piso = () =>
  textura((g, n) => {
    const h = n / 2;
    g.fillStyle = "#efe1c2";
    g.fillRect(0, 0, n, n);
    g.fillStyle = "#e0cba1";
    g.fillRect(0, 0, h, h);
    g.fillRect(h, h, h, h);
    g.strokeStyle = "rgba(120,90,50,.25)";
    g.lineWidth = 3;
    g.strokeRect(0, 0, h, h);
    g.strokeRect(h, h, h, h);
  });
const asfalto = () =>
  textura((g, n) => {
    g.fillStyle = "#4b443d";
    g.fillRect(0, 0, n, n);
    for (let i = 0; i < 900; i++) {
      const t = 50 + Math.random() * 40;
      g.fillStyle = `rgba(${t + 20},${t + 10},${t},.35)`;
      g.fillRect(Math.random() * n, Math.random() * n, 2, 2);
    }
  });

/** `malha` e `torno` vêm de ratinhos.js; `M` são os materiais de massinha. */
export function criarCozinha({ cena, cam, ratos, M, malha, torno, chao }) {
  const raiz = new Group();
  raiz.visible = false;
  cena.add(raiz);
  const mat = (color, extra) =>
    new MeshStandardMaterial({
      color,
      roughness: 0.8,
      bumpMap: M.pelo.bumpMap,
      bumpScale: 1,
      ...extra,
    });
  const D = {
    docker: mat("#2496ed"),
    dockerEsc: mat("#1a74ba"),
    tampo: mat("#f0c98a"),
    lateral: mat("#c68a4c"),
    fogao: mat("#3a342e"),
    verde: mat("#5fbf8a"),
    zona: new MeshStandardMaterial({ color: "#2496ed", transparent: true, opacity: 0.12 }),
  };
  const caixa = (w, h, d, m, x = 0, y = 0, z = 0) => malha(new BoxGeometry(w, h, d), m, x, y, z);
  const no = (g, x, y, z) => (g.position.set(x, y, z), raiz.add(g), g);

  /* Rua e contêiner do Docker que sustenta a cozinha. */
  const texRua = asfalto();
  texRua.repeat.set(12, 12);
  const rua = malha(
    new PlaneGeometry(90, 70).rotateX(-Math.PI / 2),
    mat("#ffffff", { map: texRua, bumpScale: 0 }),
  );
  rua.castShadow = false;
  no(rua, 9.6, -BASE, -6);
  for (const z of [5.4, 5.65]) no(caixa(90, 0.02, 0.12, M.girassol), 9.6, -BASE, z);
  for (let x = -20; x < 40; x += 2.4) no(caixa(1.3, 0.02, 0.14, M.branco), x, -BASE, 8.2);

  const w = BORDA.x1 - BORDA.x0,
    d = BORDA.z1 - BORDA.z0,
    cx = (BORDA.x0 + BORDA.x1) / 2,
    cz = (BORDA.z0 + BORDA.z1) / 2;
  no(caixa(w, BASE, d, D.docker), cx, -BASE / 2, cz);
  // Nervuras do contêiner, na frente e nas laterais.
  for (let x = BORDA.x0 + 0.35; x < BORDA.x1; x += 0.55)
    no(caixa(0.18, BASE * 0.8, 0.08, D.dockerEsc), x, -BASE / 2, BORDA.z1 + 0.02);
  for (const x of [BORDA.x0 - 0.02, BORDA.x1 + 0.02])
    for (let z = BORDA.z0 + 0.35; z < BORDA.z1; z += 0.55)
      no(caixa(0.08, BASE * 0.8, 0.18, D.dockerEsc), x, -BASE / 2, z);
  const texPiso = piso();
  texPiso.repeat.set(w / 1.6, d / 1.6);
  no(
    malha(
      new PlaneGeometry(w, d).rotateX(-Math.PI / 2),
      mat("#fff", { map: texPiso, bumpScale: 0.4 }),
    ),
    cx,
    0.001,
    cz,
  );
  // Mureta do fundo.
  no(caixa(w, 0.5, 0.3, D.lateral), cx, 0.25, BORDA.z0 + 0.15);

  /* Contêineres do Compose: área azul no chão com fita tracejada. */
  const zona = (x0, x1, z0, z1) => {
    no(
      malha(new PlaneGeometry(x1 - x0, z1 - z0).rotateX(-Math.PI / 2), D.zona),
      (x0 + x1) / 2,
      0.006,
      (z0 + z1) / 2,
    );
    const tira = (ax, az, bx, bz) => {
      const n = Math.max(1, Math.round(Math.hypot(bx - ax, bz - az) / 0.36));
      for (let i = 0; i < n; i++) {
        const t = (i + 0.25) / n;
        const p = caixa(bx !== ax ? 0.18 : 0.06, 0.02, bz !== az ? 0.18 : 0.06, D.docker);
        no(p, ax + (bx - ax) * t, 0.012, az + (bz - az) * t);
      }
    };
    tira(x0, z0, x1, z0);
    tira(x0, z1, x1, z1);
    tira(x0, z0, x0, z1);
    tira(x1, z0, x1, z1);
  };
  zona(2.45, 5.3, -6.25, -3.1);
  zona(5.45, 16.6, -6.25, -3.1);
  zona(2.45, 8.1, 0.35, 2.45);

  /* Faixas do pedido (ida) e do cardápio (volta), com setas. */
  const seta = new Shape([
    new Vector2(-0.16, -0.18),
    new Vector2(0.2, 0),
    new Vector2(-0.16, 0.18),
  ]);
  const faixa = (z, m, sentido) => {
    no(caixa(X.avaliador - 2.1, 0.02, 0.16, m), (2.1 + X.avaliador) / 2, 0.015, z);
    for (let x = 3; x < X.avaliador - 0.3; x += 1.4) {
      const s = malha(new ShapeGeometry(seta).rotateX(-Math.PI / 2), M.preto);
      s.rotation.y = sentido > 0 ? 0 : Math.PI;
      no(s, x + 0.7, 0.03, z);
    }
  };
  faixa(IDA, M.girassol, 1);
  faixa(VOLTA, D.verde, -1);
  // Consultas a dados: pontinhos do balcão até a despensa.
  for (const x of [X.web, X.api, X.guardiao, X.avaliador])
    for (let z = FUNDO + 0.95; z < FRENTE - 0.6; z += 0.32)
      if (Math.abs(z - IDA) > 0.15 && Math.abs(z - VOLTA) > 0.15)
        no(malha(new CylinderGeometry(0.05, 0.05, 0.02, 10), M.barro), x, 0.02, z);

  /* Bancadas do fundo. */
  const bancada = (x) => {
    const g = new Group();
    g.add(caixa(2.3, 1, 1.35, D.lateral, 0, 0.5, 0), caixa(2.42, 0.12, 1.47, D.tampo, 0, 1.06, 0));
    return no(g, x, 0, FUNDO);
  };
  const topo = 1.12;

  // 1. App web: monitor com o cardápio na tela.
  const web = bancada(X.web);
  web.add(
    caixa(0.14, 0.4, 0.14, M.cinzaEsc, 0, topo + 0.2, -0.2),
    caixa(1.3, 0.85, 0.1, M.marinho, 0, topo + 0.75, -0.2),
    caixa(1.16, 0.7, 0.02, M.papel, 0, topo + 0.75, -0.14),
    caixa(0.5, 0.06, 0.02, M.barro, -0.25, topo + 0.95, -0.12),
    caixa(0.9, 0.06, 0.02, M.girassol, -0.05, topo + 0.78, -0.12),
    caixa(0.7, 0.06, 0.02, M.folha, -0.15, topo + 0.6, -0.12),
    caixa(0.9, 0.04, 0.35, M.cinza, 0, topo + 0.02, 0.35),
  );

  // 2. API Django: passa-pratos com comandas penduradas e cadeado (login).
  const api = bancada(X.api);
  for (const l of [-1, 1]) api.add(caixa(0.08, 1.1, 0.08, M.prata, l * 0.95, topo + 0.55, -0.3));
  api.add(caixa(2, 0.08, 0.1, M.prata, 0, topo + 1.1, -0.3));
  [-0.55, 0, 0.55].forEach((x, i) => {
    const c = caixa(0.36, 0.48, 0.02, M.papel, x, topo + 0.8, -0.25);
    c.rotation.z = (i - 1) * 0.06;
    api.add(c, caixa(0.24, 0.04, 0.025, M.cinza, x, topo + 0.88, -0.24));
  });
  api.add(
    caixa(0.36, 0.3, 0.18, M.girassol, 0.75, topo + 0.15, 0.35),
    malha(new TorusGeometry(0.11, 0.035, 8, 20, Math.PI), M.prata, 0.75, topo + 0.3, 0.35),
  );

  // 3. Guardião: tábua de corte com legumes conferidos.
  const guardiao = bancada(X.guardiao);
  guardiao.add(
    caixa(1.5, 0.08, 0.95, M.juta, 0, topo + 0.04, 0.05),
    malha(new SphereGeometry(0.2, 16, 12).scale(1, 0.8, 1), M.tomate, -0.4, topo + 0.24, 0.1),
    malha(
      new CylinderGeometry(0.1, 0.03, 0.6, 12).rotateZ(Math.PI / 2),
      M.cenoura,
      0.25,
      topo + 0.18,
      0.2,
    ),
    malha(new SphereGeometry(0.16, 12, 8).scale(1.2, 0.4, 0.8), M.folha, 0.35, topo + 0.12, -0.15),
  );

  // 4. Planejador: fogão com panela.
  const planejador = bancada(X.planejador);
  planejador.add(caixa(2.1, 0.1, 1.2, D.fogao, 0, topo + 0.05, 0));
  for (const x of [-0.5, 0.5])
    planejador.add(
      malha(new TorusGeometry(0.3, 0.05, 8, 24).rotateX(Math.PI / 2), M.cinza, x, topo + 0.11, 0),
    );
  planejador.add(
    malha(
      torno(
        [
          [0, 0],
          [0.42, 0],
          [0.46, 0.4],
          [0.5, 0.44],
        ],
        28,
        false,
      ),
      M.prata,
      -0.5,
      topo + 0.12,
      0,
    ),
    malha(new CylinderGeometry(0.42, 0.42, 0.04, 28), M.sopa, -0.5, topo + 0.46, 0),
    malha(new CylinderGeometry(0.38, 0.38, 0.12, 24), M.cinzaEsc, 0.5, topo + 0.17, 0),
    caixa(0.5, 0.05, 0.08, M.cinzaEsc, 0.98, topo + 0.2, 0),
  );
  const vapor = [0, 1, 2].map((i) => {
    const o = malha(new SphereGeometry(0.12 + i * 0.03, 12, 8), M.vapor, -0.5, topo + 0.6, 0);
    planejador.add(o);
    return o;
  });

  // 5. Avaliador: pratos e a estrela da nota.
  const avaliador = bancada(X.avaliador);
  const pontas = [];
  for (let i = 0; i < 10; i++) {
    const a = Math.PI / 2 + (i * Math.PI) / 5,
      r = i % 2 ? 0.13 : 0.3;
    pontas.push(new Vector2(Math.cos(a) * r, Math.sin(a) * r));
  }
  const estrela = malha(
    new ExtrudeGeometry(new Shape(pontas), { depth: 0.08, bevelEnabled: false }),
    M.girassol,
    0.45,
    topo + 0.75,
    -0.1,
  );
  avaliador.add(
    malha(new CylinderGeometry(0.5, 0.42, 0.08, 28), M.branco, -0.35, topo + 0.04, 0.1),
    malha(new SphereGeometry(0.18, 12, 8).scale(1, 0.5, 1), M.sopa, -0.42, topo + 0.12, 0.08),
    malha(new SphereGeometry(0.1, 10, 8), M.folha, -0.2, topo + 0.12, 0.2),
    caixa(0.06, 0.5, 0.06, M.madeira, 0.45, topo + 0.25, -0.1),
    estrela,
  );

  /* Despensa da frente. */
  const caixote = (x, y, z, l = 1.25) => {
    const g = new Group();
    g.add(caixa(l, 0.9, 1, M.madeira, 0, 0.45, 0));
    for (const yy of [0.2, 0.7]) g.add(caixa(l + 0.04, 0.12, 1.04, M.juta, 0, yy, 0));
    return no(g, x, y, z);
  };
  // PostgreSQL: caixotes com o símbolo de banco de dados.
  const banco = (g) => {
    for (let i = 0; i < 3; i++)
      g.add(malha(new CylinderGeometry(0.32, 0.32, 0.14, 24), M.anil, 0, 0.98 + i * 0.18, 0));
  };
  banco(caixote(4.4, 0, FRENTE));
  banco(caixote(5.8, 0, FRENTE));
  const alto = caixote(5.1, 0.9, FRENTE - 0.1, 1.1);
  banco(alto);
  alto.add(caixa(0.28, 0.22, 0.12, M.barro, 0.35, 1.25, 0.45));

  // NUTRIpédia: estante de livros.
  const estante = new Group();
  estante.add(
    caixa(1.9, 1.7, 0.1, M.madeira, 0, 0.85, -0.25),
    caixa(0.1, 1.7, 0.6, M.madeira, -0.9, 0.85, 0),
    caixa(0.1, 1.7, 0.6, M.madeira, 0.9, 0.85, 0),
    caixa(1.9, 0.1, 0.6, M.madeira, 0, 0.05, 0),
    caixa(1.9, 0.08, 0.6, M.madeira, 0, 0.85, 0),
    caixa(1.9, 0.1, 0.6, M.madeira, 0, 1.65, 0),
  );
  const cores = [M.barro, M.folha, M.anil, M.girassol, M.papel, M.rosa, M.barro, M.anil];
  [0.1, 0.9].forEach((y, k) =>
    cores.forEach((m, i) => {
      const h = 0.5 + ((i * 7 + k * 3) % 4) * 0.07;
      const l = caixa(0.17, h, 0.42, m, -0.68 + i * 0.195, y + h / 2, 0);
      if (i === 7 - k * 3) l.rotation.z = -0.25;
      estante.add(l);
    }),
  );
  no(estante, X.guardiao, 0, FRENTE);

  // Infra Docker: a baleia carregando contêineres.
  const baleia = new Group();
  baleia.add(
    malha(
      new CapsuleGeometry(0.55, 1.1, 8, 20).rotateZ(Math.PI / 2).scale(1, 0.85, 1),
      D.docker,
      0,
      0.55,
      0,
    ),
    malha(
      new ConeGeometry(0.35, 0.6, 12).rotateZ(-Math.PI / 2).scale(1, 1, 0.4),
      D.docker,
      1.2,
      0.85,
      0,
    ),
    malha(new SphereGeometry(0.08, 10, 8), M.preto, -0.75, 0.75, 0.42),
    malha(new SphereGeometry(0.03, 8, 6), M.branco, -0.73, 0.78, 0.49),
  );
  [
    [-0.45, 0, M.girassol],
    [-0.05, 0, M.barro],
    [0.35, 0, M.folha],
    [-0.25, 1, M.papel],
    [0.15, 1, M.anil],
    [-0.05, 2, M.rosa],
  ].forEach(([x, n, m]) => baleia.add(caixa(0.36, 0.26, 0.5, m, x, 1.12 + n * 0.28, 0)));
  no(baleia, X.planejador, 0, FRENTE);

  // Rede SOM: caixote com a grade de neurônios.
  const som = caixote(X.avaliador, 0, FRENTE, 1.5);
  for (let i = 0; i < 9; i++) {
    const m = i === 4 ? M.girassol : i % 2 ? M.broto : M.folha;
    som.add(
      caixa(0.3, 0.14, 0.24, m, -0.4 + (i % 3) * 0.4, 0.97, -0.28 + Math.floor(i / 3) * 0.28),
    );
  }

  // Calçada do cliente e nuvem da LLM, do lado de fora.
  no(caixa(1.4, 0.2, 2.4, M.cinza), 0.6, -BASE + 0.1, -2);
  const nuvem = new Group();
  [
    [0, 0, 0, 0.55],
    [0.55, -0.1, 0, 0.42],
    [-0.55, -0.12, 0, 0.4],
    [0.25, 0.3, 0, 0.38],
  ].forEach(([x, y, z, r]) => nuvem.add(malha(new SphereGeometry(r, 18, 12), M.branco, x, y, z)));
  no(nuvem, 17.5, 2.4, -5.2);

  /* Elenco: o cliente, os três agentes e o garçom. */
  const ELENCO = {
    livre: { pos: [0.6, -BASE + 0.2, -2], s: 0.8, pose: "acena", olha: 0.6 },
    guardiao: { pos: [X.guardiao, 0, FUNDO - 1.05], s: 0.85, pose: "escudo" },
    planejador: { pos: [X.planejador, 0, FUNDO - 1.05], s: 0.85, pose: "livro" },
    avaliador: { pos: [X.avaliador, 0, FUNDO - 1.05], s: 0.85, pose: "lupa" },
    garcom: { s: 0.72, pose: "prato" },
  };
  const ids = Object.keys(ELENCO);
  // Caminho do garçom: ida com paradas em cada estação, volta com o prato.
  const trilha = [];
  const vai = (x, z) => trilha.push({ x, z });
  const para = (s) => trilha.push({ para: s });
  vai(1.9, IDA);
  para(0.6);
  for (const k of ["web", "api", "guardiao", "planejador", "avaliador"]) {
    vai(X[k], IDA);
    para(0.7);
  }
  vai(X.avaliador + 0.9, (IDA + VOLTA) / 2);
  vai(X.avaliador, VOLTA);
  vai(1.9, VOLTA);
  vai(1.3, (IDA + VOLTA) / 2);
  vai(1.9, IDA);
  const VEL = 2;
  const trechos = [];
  let antes = trilha[0],
    total = 0;
  for (const p of trilha.slice(1)) {
    if (p.para) {
      trechos.push({ de: antes, ate: antes, dur: p.para, inicio: total, para: true });
      total += p.para;
      continue;
    }
    const dur = Math.hypot(p.x - antes.x, p.z - antes.z) / VEL;
    trechos.push({ de: antes, ate: p, dur, inicio: total });
    total += dur;
    antes = p;
  }

  const camInicio = cam.position.clone();
  const olhar = new Vector3();
  let ativo = false,
    t = 0,
    giro = 0,
    partida = -Infinity; // pelo relógio: a câmera chega junto com os rótulos do HTML

  function atualizar(dt) {
    if (!ativo) return;
    t += dt;
    const v = suave((performance.now() - partida) / 1000 / VOO);
    cam.position.lerpVectors(camInicio, OLHO, v);
    olhar.set(camInicio.x, camInicio.y, 0).lerp(MIRA, v);
    cam.lookAt(olhar);

    for (const id in ratos) if (!ELENCO[id]) ratos[id].raiz.visible = false;
    const u = (t * 1) % total;
    const tr = trechos.find((s) => u >= s.inicio && u < s.inicio + s.dur) ?? trechos.at(-1);
    const k = tr.dur ? (u - tr.inicio) / tr.dur : 0;
    const gx = tr.de.x + (tr.ate.x - tr.de.x) * k,
      gz = tr.de.z + (tr.ate.z - tr.de.z) * k;
    const querGiro = tr.para ? Math.PI : Math.atan2(tr.ate.x - tr.de.x, tr.ate.z - tr.de.z);
    let dg = ((querGiro - giro + Math.PI * 3) % (Math.PI * 2)) - Math.PI;
    giro += dg * (1 - Math.exp(-dt * 10));

    ids.forEach((id) => {
      const e = ELENCO[id],
        r = ratos[id];
      const anda = id === "garcom" && !tr.para;
      r.dentro = true;
      r.marca = { pose: e.pose, s: e.s, olha: e.olha };
      r.s = e.s;
      // Truque: um alvo distante faz o Ratinho mexer as pernas; a posição vem daqui.
      r.x = 0;
      r.alvo = anda ? 1 : 0;
      r.vel = VEL;
      const o = r.raiz;
      o.visible = true;
      if (id === "garcom") o.position.set(gx, 0, gz);
      else o.position.set(...e.pos);
      o.rotation.y = id === "garcom" ? giro : 0;
      o.scale.setScalar(e.s);
    });

    estrela.rotation.y = t * 1.6;
    nuvem.position.y = 2.4 + Math.sin(t * 1.2) * 0.12;
    vapor.forEach((o, i) => {
      const f = (t * 0.5 + i / 3) % 1;
      o.position.set(-0.5 + Math.sin(f * 6 + i) * 0.08, topo + 0.55 + f * 1.1, 0);
      o.scale.setScalar(0.6 + f);
      o.material.opacity = 0.5 * (1 - f);
    });
  }

  // Pontos que o HTML usa para pôr os rótulos, em coordenadas da cozinha.
  const ANCORAS = {
    voce: [0.6, 1.1, -2],
    web: [X.web, 2.35, FUNDO],
    api: [X.api, 2.5, FUNDO],
    guardiao: [X.guardiao, 2.25, FUNDO - 1.05],
    planejador: [X.planejador, 2.25, FUNDO - 1.05],
    avaliador: [X.avaliador, 2.25, FUNDO - 1.05],
    postgres: [5.1, -BASE / 2, BORDA.z1],
    nutripedia: [X.guardiao, -BASE / 2, BORDA.z1],
    docker: [X.planejador, -BASE / 2, BORDA.z1],
    som: [X.avaliador, -BASE / 2, BORDA.z1],
    llm: [17.5, 1.6, -5.2],
    app: [2.45, 0, -6.25],
    apiZona: [5.45, 0, -6.25],
    postgresZona: [2.45, 0, 0.35],
  };

  return {
    atualizar,
    get ativo() {
      return ativo;
    },
    /** `pronto` pula o voo da câmera. */
    entrar(pronto) {
      ativo = raiz.visible = true;
      chao.visible = false;
      t = 0;
      partida = pronto ? -Infinity : performance.now();
      giro = 0;
      for (const id in ratos)
        if (!ELENCO[id]) {
          ratos[id].dentro = false;
          ratos[id].marca = null;
        }
      ids.forEach((id) =>
        ratos[id].raiz.traverse((o) => o.isMesh && (o.castShadow = !o.material.transparent)),
      );
      atualizar(0);
    },
    concluir() {
      partida = -Infinity;
    },
    sair() {
      if (!ativo) return;
      ativo = raiz.visible = false;
      chao.visible = true;
      cam.position.copy(camInicio);
      cam.rotation.set(0, 0, 0);
      // Quem estava na cozinha some, em vez de atravessar o slide seguinte andando.
      ids.forEach((id) => {
        ratos[id].dentro = ratos[id].raiz.visible = false;
        ratos[id].marca = null;
      });
    },
    /** Posição de cada rótulo em px do palco, com a câmera já sobre a cozinha. */
    ancoras() {
      const p = cam.position.clone(),
        q = cam.quaternion.clone();
      cam.position.copy(OLHO);
      cam.lookAt(MIRA);
      cam.updateMatrixWorld();
      const saida = {};
      for (const [k, [x, y, z]] of Object.entries(ANCORAS)) {
        const s = new Vector3(x, y, z).project(cam);
        saida[k] = [Math.round(((s.x + 1) / 2) * 1920), Math.round(((1 - s.y) / 2) * 1080)];
      }
      cam.position.copy(p);
      cam.quaternion.copy(q);
      cam.updateMatrixWorld();
      return saida;
    },
  };
}
