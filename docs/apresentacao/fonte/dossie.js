// História do Ratoqueiro (slides 2 a 4): a moto, a rua de Ratópolis à noite e as cenas do dossiê.
// O Ratoqueiro é um Ratinho de ratinhos.js (traço "motoboy"); aqui ele ganha moto, câmera e roteiro.
// Empacotado junto com ratinhos.js.
import {
  BoxGeometry,
  CanvasTexture,
  CapsuleGeometry,
  CylinderGeometry,
  DirectionalLight,
  ExtrudeGeometry,
  Group,
  MeshStandardMaterial,
  PlaneGeometry,
  RepeatWrapping,
  Shape,
  SphereGeometry,
  SRGBColorSpace,
  TorusGeometry,
  Vector3,
} from "three";

const CHAO = 0.62;
const limita = (x) => Math.max(0, Math.min(1, x));
const suave = (x) => ((x = limita(x)), x * x * (3 - 2 * x));
const mistura = (a, b, t) => a + (b - a) * t;

/* Roteiro de cada slide: câmera (olho, mira e deriva por segundo) e onde ficam moto e piloto. */
const CENAS = {
  // A moto chega pela direita, freia e o piloto olha para a câmera.
  manchete: {
    olho: [15.6, 2.7, 17],
    mira: [11.3, 2.15, 0],
    deriva: [-0.05, 0, -0.06],
    rua: true,
  },
  // Retrato do sujeito ao lado da moto estacionada, para a ficha à direita.
  ficha: {
    olho: [7.2, 2.9, 14.5],
    mira: [6.8, 2.1, 0],
    deriva: [0.03, 0, -0.04],
    rua: true,
  },
  // Câmera do palco: o sopão do slide seguinte cai atrás dele com o mesmo enquadramento.
  missao: { rua: false },
};
const CHEGA = { de: 31, ate: 12.6, inicio: 0.35, dur: 2.5 };

function textura(desenho, w = 256, h = w) {
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  desenho(c.getContext("2d"), w, h);
  const t = new CanvasTexture(c);
  t.colorSpace = SRGBColorSpace;
  t.wrapS = t.wrapT = RepeatWrapping;
  t.anisotropy = 4;
  return t;
}

/** `malha`, `torno`, `bola` e `tubo` vêm de ratinhos.js; `M` são os materiais de massinha. */
export function criarDossie({ cena, cam, ratos, M, malha, torno, bola, tubo: tuboGeo, chao }) {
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
    lataria: mat("#d8262b", { roughness: 0.45 }),
    latariaEsc: mat("#a51c20", { roughness: 0.5 }),
    pneu: mat("#1a1716", { roughness: 0.95 }),
    farol: mat("#fff1b8", { emissive: "#ffd36b", emissiveIntensity: 1.4, bumpScale: 0 }),
    lanterna: mat("#ff4a3a", { emissive: "#ff2a1a", emissiveIntensity: 1.2, bumpScale: 0 }),
    fumaca: mat("#cfd6de", { transparent: true, opacity: 0.4, bumpScale: 0, depthWrite: false }),
    janela: mat("#ffd27a", { emissive: "#ffb347", emissiveIntensity: 0.9, bumpScale: 0 }),
    predio: mat("#1c2433", { roughness: 0.95 }),
    predioEsc: mat("#141a26", { roughness: 0.95 }),
  };
  const no = (o, x = 0, y = 0, z = 0) => (o.position.set(x, y, z), o);

  /* ---------- moto: frente em +x, rodas no chão local y = 0 ---------- */
  const moto = new Group();
  const carro = new Group(); // inclina na freada e balança no motor ligado
  moto.add(carro);
  const roda = (x) => {
    const g = new Group();
    g.add(malha(new TorusGeometry(0.34, 0.12, 12, 30), D.pneu));
    g.add(malha(new CylinderGeometry(0.23, 0.23, 0.1, 22).rotateX(Math.PI / 2), M.prata));
    g.add(malha(new CylinderGeometry(0.08, 0.08, 0.2, 12).rotateX(Math.PI / 2), M.cinzaEsc));
    for (let i = 0; i < 5; i++) {
      const raio = malha(new BoxGeometry(0.42, 0.035, 0.03), M.cinzaEsc);
      raio.rotation.z = (i * Math.PI) / 5;
      g.add(raio);
    }
    no(g, x, 0.46, 0);
    carro.add(g);
    return g;
  };
  const rodas = [roda(1.02), roda(-1.02)];
  const tubo = (pts, r, m) =>
    malha(
      tuboGeo(
        pts.map((p) => new Vector3(...p)),
        r,
      ),
      m,
    );
  // Garfo, quadro, balança e escapamento.
  for (const z of [-0.13, 0.13]) {
    carro.add(
      tubo(
        [
          [1.02, 0.46, z],
          [0.86, 0.95, z],
          [0.72, 1.4, z],
        ],
        0.045,
        M.prata,
      ),
    );
    carro.add(
      tubo(
        [
          [-1.02, 0.46, z],
          [-0.5, 0.58, z * 1.3],
          [-0.05, 0.66, z],
        ],
        0.05,
        M.cinzaEsc,
      ),
    );
  }
  carro.add(
    tubo(
      [
        [0.72, 1.32, 0],
        [0.3, 0.88, 0],
        [-0.1, 0.66, 0],
      ],
      0.06,
      M.cinzaEsc,
    ),
  );
  carro.add(
    tubo(
      [
        [0.18, 0.5, 0.2],
        [-0.3, 0.46, 0.27],
        [-0.9, 0.6, 0.28],
        [-1.28, 0.74, 0.28],
      ],
      0.06,
      M.prata,
    ),
    no(
      malha(new CylinderGeometry(0.085, 0.085, 0.08, 14).rotateZ(Math.PI / 2), M.cinzaEsc),
      -1.3,
      0.75,
      0.28,
    ),
  );
  // Motor, tanque, banco e laterais.
  carro.add(
    no(malha(new BoxGeometry(0.62, 0.42, 0.36), M.cinzaEsc), 0.05, 0.6, 0),
    no(
      malha(new CylinderGeometry(0.17, 0.17, 0.4, 16).rotateX(Math.PI / 2), M.cinza),
      0.25,
      0.55,
      0,
    ),
  );
  for (let i = 0; i < 4; i++)
    carro.add(no(malha(new BoxGeometry(0.04, 0.3, 0.42), M.cinza), -0.12 + i * 0.09, 0.66, 0));
  carro.add(
    no(malha(bola(0.36, 1.45, 0.7, 0.82), D.lataria), 0.28, 1.1, 0),
    no(malha(bola(0.1, 1, 0.35, 1.6), M.branco), 0.3, 1.27, 0),
    no(
      malha(
        new CapsuleGeometry(0.17, 0.72, 4, 12).rotateZ(Math.PI / 2).scale(1, 0.75, 1.35),
        M.escuro,
      ),
      -0.42,
      1.1,
      0,
    ),
    no(malha(bola(0.3, 1.5, 0.6, 0.75), D.lataria), -0.62, 0.86, 0),
    no(malha(bola(0.22, 1.9, 0.45, 0.75), D.lataria), -1.05, 1.02, 0),
    no(malha(new BoxGeometry(0.08, 0.1, 0.28), D.lanterna), -1.44, 1.02, 0),
  );
  // Para-lamas da frente.
  const paralama = malha(
    new TorusGeometry(0.5, 0.07, 8, 18, Math.PI * 0.62),
    D.lataria,
    1.02,
    0.46,
    0,
  );
  paralama.rotation.z = Math.PI * 0.2;
  carro.add(paralama);
  // Farol, guidão, manoplas e retrovisores.
  carro.add(
    no(
      malha(new CylinderGeometry(0.17, 0.14, 0.14, 20).rotateZ(Math.PI / 2), M.prata),
      0.86,
      1.4,
      0,
    ),
    no(
      malha(new CylinderGeometry(0.135, 0.135, 0.02, 20).rotateZ(Math.PI / 2), D.farol),
      0.94,
      1.4,
      0,
    ),
    tubo(
      [
        [0.66, 1.55, -0.48],
        [0.74, 1.6, -0.2],
        [0.74, 1.6, 0.2],
        [0.66, 1.55, 0.48],
      ],
      0.04,
      M.escuro,
    ),
  );
  for (const z of [-1, 1]) {
    carro.add(
      no(
        malha(new CapsuleGeometry(0.055, 0.16, 4, 10).rotateX(Math.PI / 2), D.pneu),
        0.64,
        1.55,
        z * 0.52,
      ),
      tubo(
        [
          [0.7, 1.6, z * 0.36],
          [0.64, 1.86, z * 0.42],
        ],
        0.018,
        M.escuro,
      ),
      no(malha(bola(0.08, 0.5, 1, 1.3), M.escuro), 0.64, 1.9, z * 0.43),
    );
  }
  // Placa de Ratópolis.
  const placa = malha(
    new PlaneGeometry(0.42, 0.22).rotateY(-Math.PI / 2),
    mat("#fff", {
      bumpScale: 0,
      map: textura(
        (g, w, h) => {
          g.fillStyle = "#f4f1e8";
          g.fillRect(0, 0, w, h);
          g.fillStyle = "#1e3a8a";
          g.fillRect(0, 0, w, h * 0.24);
          g.fillStyle = "#fff";
          g.font = "bold 22px sans-serif";
          g.textAlign = "center";
          g.fillText("RATÓPOLIS", w / 2, h * 0.19);
          g.fillStyle = "#1f1b16";
          g.font = "bold 64px monospace";
          g.fillText("RTP5X2", w / 2, h * 0.82);
        },
        256,
        134,
      ),
    }),
    -1.46,
    0.82,
    0,
  );
  carro.add(placa);
  // Descanso lateral: só aparece com a moto estacionada.
  const descanso = tubo(
    [
      [-0.1, 0.55, 0.22],
      [-0.25, 0.02, 0.48],
    ],
    0.03,
    M.cinzaEsc,
  );
  carro.add(descanso);
  // Fumaça do escapamento.
  const fumaca = Array.from({ length: 7 }, (_, i) => {
    const o = malha(bola(0.13), D.fumaca);
    o.castShadow = false;
    moto.add(o);
    return { o, fase: i / 7 };
  });
  raiz.add(moto);

  /* ---------- rua e prédios de Ratópolis ---------- */
  const rua = new Group();
  const asfalto = textura((g, n) => {
    g.fillStyle = "#2a2a2e";
    g.fillRect(0, 0, n, n);
    for (let i = 0; i < 1400; i++) {
      const t = 40 + Math.random() * 40;
      g.fillStyle = `rgba(${t},${t},${t + 6},.5)`;
      g.fillRect(Math.random() * n, Math.random() * n, 2, 2);
    }
  });
  asfalto.repeat.set(24, 3);
  const pista = malha(
    new PlaneGeometry(80, 9).rotateX(-Math.PI / 2),
    mat("#fff", { map: asfalto, bumpScale: 0 }),
    10,
    CHAO - 0.005,
    -1,
  );
  pista.castShadow = false;
  rua.add(pista);
  for (let x = -30; x < 50; x += 2.2)
    rua.add(no(malha(new BoxGeometry(1.2, 0.01, 0.13), M.girassol), x, CHAO, -0.9));
  rua.add(
    no(malha(new BoxGeometry(80, 0.18, 0.5), M.cinza), 10, CHAO + 0.09, 3.3),
    no(malha(new BoxGeometry(80, 0.18, 0.5), M.cinza), 10, CHAO + 0.09, -5.4),
  );
  const fachada = textura((g, n) => {
    g.fillStyle = "#1c2433";
    g.fillRect(0, 0, n, n);
    for (let y = 0; y < 4; y++)
      for (let x = 0; x < 4; x++) {
        const acesa = (x * 7 + y * 13) % 5 < 2;
        g.fillStyle = acesa ? "#ffcf6e" : "#2b3549";
        g.fillRect(x * 64 + 16, y * 64 + 14, 32, 38);
      }
  });
  [
    [-8, 7, 4],
    [-2, 11, 5],
    [4.5, 8, 4],
    [10, 13, 6],
    [16.5, 9, 4.5],
    [22, 12, 5],
    [28, 8, 4],
  ].forEach(([x, h, w], i) => {
    const t = fachada.clone();
    t.repeat.set(w / 1.6, h / 1.6);
    t.needsUpdate = true;
    const p = malha(new BoxGeometry(w, h, 3), [
      D.predioEsc,
      D.predioEsc,
      D.predioEsc,
      D.predioEsc,
      new MeshStandardMaterial({
        map: t,
        roughness: 0.9,
        emissive: "#ffb347",
        emissiveMap: t,
        emissiveIntensity: 0.45,
      }),
      D.predioEsc,
    ]);
    no(p, x * 1.4 - 2, CHAO + h / 2 - 0.3, -19 - (i % 3) * 3);
    p.castShadow = false;
    rua.add(p);
  });
  // Poste com luz alaranjada, bom para o clima de vigilância.
  const poste = new Group();
  poste.add(
    no(malha(new CylinderGeometry(0.07, 0.09, 5.2, 12), M.cinzaEsc), 0, 2.6, 0),
    tubo(
      [
        [0, 5.1, 0],
        [0.4, 5.5, 0],
        [1.1, 5.5, 0],
      ],
      0.06,
      M.cinzaEsc,
    ),
    no(malha(bola(0.22, 1.4, 0.5, 1), D.farol), 1.15, 5.38, 0),
  );
  no(poste, 17.5, CHAO, -4.4);
  rua.add(poste);
  raiz.add(rua);
  const recorte = new DirectionalLight("#ff9a3c", 2.4);
  recorte.position.set(22, 7, -6);
  recorte.target.position.set(12, 1, 0);
  raiz.add(recorte, recorte.target);

  /* ---------- comidas e dúvidas em volta do Ratoqueiro (missão) ---------- */
  const comidas = new Group();
  const hamburguer = new Group();
  hamburguer.add(
    no(malha(bola(0.3, 1, 0.45, 1), M.madeira), 0, -0.14, 0),
    no(malha(new CylinderGeometry(0.31, 0.31, 0.1, 22), M.escuro), 0, -0.02, 0),
    no(malha(new CylinderGeometry(0.33, 0.33, 0.035, 22), M.girassol), 0, 0.05, 0),
    no(malha(new CylinderGeometry(0.34, 0.32, 0.04, 22), M.folha), 0, 0.09, 0),
    no(
      malha(
        new SphereGeometry(0.3, 22, 12, 0, Math.PI * 2, 0, Math.PI / 2).scale(1, 0.75, 1),
        M.madeira,
      ),
      0,
      0.11,
      0,
    ),
  );
  const refri = new Group();
  refri.add(
    malha(new CylinderGeometry(0.17, 0.17, 0.5, 20), M.camisa),
    no(malha(new CylinderGeometry(0.175, 0.175, 0.12, 20), M.branco), 0, 0.02, 0),
    no(malha(new CylinderGeometry(0.15, 0.17, 0.05, 20), M.prata), 0, 0.27, 0),
  );
  const maca = new Group();
  maca.add(
    malha(bola(0.24, 1.05, 0.95, 1.05), M.tomate),
    no(malha(new CylinderGeometry(0.02, 0.025, 0.14, 6), M.terra), 0, 0.26, 0),
    no(malha(bola(0.08, 1.6, 0.4, 0.8), M.folha), 0.09, 0.3, 0),
  );
  const fatia = new Shape();
  fatia.moveTo(0, -0.42).lineTo(0.3, 0.2).quadraticCurveTo(0, 0.32, -0.3, 0.2).lineTo(0, -0.42);
  const pizza = new Group();
  pizza.add(
    malha(
      new ExtrudeGeometry(fatia, { depth: 0.07, bevelSize: 0.02, bevelThickness: 0.02 }),
      M.girassol,
    ),
    no(malha(bola(0.06, 1, 1, 0.4), M.tomate), 0.06, 0.02, 0.09),
    no(malha(bola(0.05, 1, 1, 0.4), M.tomate), -0.08, 0.12, 0.09),
    no(malha(bola(0.05, 1, 1, 0.4), M.tomate), 0.02, -0.18, 0.09),
  );
  const salada = new Group();
  salada.add(
    malha(
      torno(
        [
          [0, -0.14],
          [0.24, -0.12],
          [0.36, 0.02],
          [0.38, 0.12],
          [0.35, 0.12],
        ],
        26,
      ),
      M.branco,
    ),
    no(malha(bola(0.2, 1.5, 0.5, 1.5), M.folha), 0, 0.12, 0),
    no(malha(bola(0.07), M.tomate), 0.12, 0.17, 0.05),
    no(malha(bola(0.06), M.cenoura), -0.12, 0.17, -0.03),
  );
  const cenoura = new Group();
  cenoura.add(
    malha(
      torno(
        [
          [0, -0.32],
          [0.05, -0.2],
          [0.1, 0.1],
          [0.08, 0.16],
          [0, 0.18],
        ],
        14,
      ),
      M.cenoura,
    ),
    no(malha(bola(0.05, 0.6, 2.2, 0.6), M.folha), 0, 0.28, 0),
  );
  const interrogacao = () => {
    const g = new Group();
    const curva = malha(new TorusGeometry(0.2, 0.07, 10, 26, Math.PI * 1.45), M.papel, 0, 0.28, 0);
    curva.rotation.z = -Math.PI * 0.45;
    g.add(
      curva,
      no(malha(new CapsuleGeometry(0.07, 0.12, 4, 10), M.papel), 0, -0.01, 0),
      no(malha(bola(0.085), M.papel), 0, -0.28, 0),
    );
    return g;
  };
  const orbita = [hamburguer, salada, refri, maca, pizza, cenoura].map((o, i) => {
    o.scale.setScalar(1.35);
    comidas.add(o);
    return { o, a: (i / 6) * Math.PI * 2, y: i % 2 ? 0.5 : -0.25 };
  });
  const duvidas = [-0.7, 0, 0.7].map((x, i) => {
    const o = interrogacao();
    comidas.add(o);
    return { o, x, fase: i * 0.45 };
  });
  raiz.add(comidas);

  /* ---------- estado ---------- */
  const camInicio = cam.position.clone();
  const olhar = new Vector3();
  const cabeca = new Vector3();
  let ativo = false,
    nome = null,
    t = 0;
  const piloto = () => ratos.ratoqueiro;

  function poseMoto(x, z, rumo) {
    moto.position.set(x, CHAO, z);
    moto.rotation.y = rumo;
  }

  function atualizar(dt) {
    if (!ativo) return;
    t += dt;
    const c = CENAS[nome];
    const r = piloto();
    r.dentro = true;
    r.x = r.alvo = 0;
    r.raiz.visible = true;

    if (c.olho) {
      const k = Math.min(t, 20);
      cam.position.set(
        c.olho[0] + c.deriva[0] * k,
        c.olho[1] + c.deriva[1] * k,
        c.olho[2] + c.deriva[2] * k,
      );
      cam.lookAt(olhar.set(...c.mira));
    } else {
      cam.position.copy(camInicio);
      cam.rotation.set(0, 0, 0);
    }
    rua.visible = recorte.visible = c.rua;
    moto.visible = nome !== "missao";
    comidas.visible = nome === "missao";
    chao.visible = !c.rua;

    if (nome === "manchete") {
      // Freada com desaceleração constante: a velocidade cai em linha reta até zero.
      const u = limita((t - CHEGA.inicio) / CHEGA.dur);
      const x = CHEGA.ate + (CHEGA.de - CHEGA.ate) * (1 - u) ** 2;
      poseMoto(x, 0.35, Math.PI);
      const vel = (2 * (CHEGA.de - CHEGA.ate) * (1 - u)) / CHEGA.dur;
      rodas.forEach((w) => (w.rotation.z += (vel * dt) / 0.46));
      const fim = t - CHEGA.inicio - CHEGA.dur;
      const freio = fim > 0 ? Math.exp(-fim * 5) * Math.sin(fim * 14) * 0.05 : 0;
      carro.rotation.z = -freio - (u > 0.75 && u < 1 ? (u - 0.75) * 0.25 : 0);
      carro.position.y =
        u < 1 ? Math.abs(Math.sin(t * 22)) * 0.012 : Math.abs(Math.sin(t * 30)) * 0.006;
      descanso.visible = false;
      montar(r, fim);
    } else if (nome === "ficha") {
      poseMoto(5.75, -1.0, -0.6);
      carro.rotation.z = 0;
      carro.rotation.x = 0.08; // apoiada no descanso
      carro.position.y = 0;
      descanso.visible = true;
      r.pernas.forEach((p) => (p.rotation.z = 0));
      r.marca = { pose: "solto", s: 1 };
      r.s = 1;
      r.raiz.position.set(3.45, CHAO, 0.9);
      r.raiz.rotation.set(0, 0.28, 0);
      r.raiz.scale.setScalar(1);
      r.capacete(true);
    } else {
      // Missão: em pé no centro do palco, capacete na mão e comida girando em volta.
      r.marca = { pose: "pensa", s: 1.6 };
      r.s = 1.6;
      r.raiz.position.set(9.6, CHAO, 0);
      r.raiz.rotation.set(0, 0, 0);
      r.raiz.scale.setScalar(1.6);
      r.capacete(false);
      r.pernas.forEach((p) => (p.rotation.z = 0));
      r.cabeca.rotation.y = Math.sin(t * 0.9) * 0.45;
      const cy = CHAO + 2.45;
      orbita.forEach(({ o, a, y }, i) => {
        const g = a + t * 0.45;
        const nasce = suave((t - 0.5 - i * 0.18) / 0.5);
        o.position.set(
          9.6 + Math.cos(g) * 3,
          cy + y + Math.sin(t * 1.3 + i) * 0.12,
          Math.sin(g) * 1.5 - 0.3,
        );
        o.rotation.set(Math.sin(t + i) * 0.3, t * 0.8 + i, 0);
        o.scale.setScalar(1.75 * nasce + 0.001);
      });
      duvidas.forEach(({ o, x, fase }, i) => {
        const nasce = suave((t - 1.4 - fase) / 0.4);
        o.position.set(
          9.6 + x * 1.2,
          CHAO + 4.8 + (i === 1 ? 0.4 : 0) + Math.sin(t * 2.2 + i) * 0.08,
          0.2,
        );
        o.rotation.set(0, Math.sin(t * 1.5 + i) * 0.4, (1 - i) * 0.25);
        o.scale.setScalar(nasce * (i === 1 ? 1.25 : 0.95) + 0.001);
      });
    }

    // Fumaça: sai do escapamento e sobe se desfazendo.
    fumaca.forEach(({ o, fase }) => {
      const f = (t * 1.6 + fase) % 1;
      o.visible = nome === "manchete";
      o.position.set(-1.35 - f * 0.9, 0.75 + f * 0.55, 0.28 + f * 0.2);
      o.scale.setScalar(0.4 + f * 1.4);
      o.material.opacity = 0.35 * (1 - f);
    });
  }

  /* Piloto na moto: sentado no banco, mãos no guidão; parado, põe o pé no chão e olha a câmera. */
  const assento = new Vector3();
  function montar(r, parado) {
    r.marca = { pose: "pilota", s: 1 };
    r.s = 1;
    r.capacete(true);
    moto.updateMatrixWorld();
    carro.localToWorld(assento.set(-0.28, 0.82, 0));
    r.raiz.position.copy(assento);
    r.raiz.rotation.set(0, moto.rotation.y + Math.PI / 2, 0);
    r.raiz.scale.setScalar(1);
    const desce = suave(parado / 0.5);
    // Índice 1 fica do lado da câmera: é o pé que desce.
    r.pernas[0].rotation.set(-1.15, 0, -0.08);
    r.pernas[1].rotation.set(mistura(-1.15, -0.15, desce), 0, mistura(0.08, 0.32, desce));
    const olha = suave((parado - 0.35) / 0.6);
    r.cabeca.rotation.y = mistura(0, 1.05, olha);
    r.cabeca.rotation.x = mistura(0.05, -0.05, olha);
  }

  return {
    atualizar,
    get ativo() {
      return ativo;
    },
    /** Liga a cena do slide; `pronto` pula a chegada e as entradas. */
    entrar(qual, pronto) {
      const novo = nome !== qual;
      ativo = raiz.visible = true;
      nome = qual;
      if (novo || pronto) t = pronto ? 30 : 0;
      for (const id in ratos)
        if (id !== "ratoqueiro") {
          ratos[id].dentro = ratos[id].raiz.visible = false;
          ratos[id].marca = null;
        }
      atualizar(0);
    },
    concluir() {
      if (ativo) t = Math.max(t, 30);
    },
    sair() {
      if (!ativo) return;
      ativo = raiz.visible = false;
      nome = null;
      chao.visible = true;
      cam.position.copy(camInicio);
      cam.rotation.set(0, 0, 0);
      const r = piloto();
      r.dentro = r.raiz.visible = false;
      r.marca = null;
    },
    /** Cabeça do Ratoqueiro em px do palco, para a mira do HTML acompanhar. */
    mira() {
      if (!ativo || nome === "missao") return null;
      piloto().cabeca.getWorldPosition(cabeca);
      cabeca.y += 0.25;
      const s = cabeca.project(cam);
      return [((s.x + 1) / 2) * 1920, ((1 - s.y) / 2) * 1080];
    },
  };
}
