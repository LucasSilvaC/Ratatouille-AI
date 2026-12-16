// Ratinhos 3D de massinha, modelados a partir de apps/web/public/illustrations/auth-chef.webp.
// Fonte do arquivo ../assets/ratinhos.js (veja o README para gerar de novo).
import {
  BoxGeometry,
  BufferGeometry,
  CanvasTexture,
  CapsuleGeometry,
  CatmullRomCurve3,
  CylinderGeometry,
  DoubleSide,
  DirectionalLight,
  Group,
  HemisphereLight,
  InstancedMesh,
  Matrix4,
  LatheGeometry,
  Mesh,
  MeshStandardMaterial,
  Path,
  PCFShadowMap,
  PerspectiveCamera,
  PlaneGeometry,
  RepeatWrapping,
  Scene,
  ShadowMaterial,
  Shape,
  ShapeGeometry,
  ExtrudeGeometry,
  SphereGeometry,
  SplineCurve,
  TorusGeometry,
  TubeGeometry,
  Vector2,
  Vector3,
  WebGLRenderer,
} from "three";
import { criarCaldeirao } from "./caldeirao.js";
import { criarCozinha } from "./cozinha3d.js";
import { criarDossie } from "./dossie.js";

// 1 unidade = 100 px do palco de 1920 x 1080, medido no plano z = 0.
const PX = 100,
  LARG = 19.2,
  ALT = 10.8,
  CHAO = 0.62;
const v = (x, y, z) => new Vector3(x, y, z);
const mistura = (a, b, t) => a + (b - a) * t;

/* ---------- massinha ---------- */
function texturaMassa() {
  const n = 128,
    c = document.createElement("canvas");
  c.width = c.height = n;
  const g = c.getContext("2d");
  g.fillStyle = "#888";
  g.fillRect(0, 0, n, n);
  for (let i = 0; i < 1500; i++) {
    const t = 90 + Math.random() * 95;
    g.fillStyle = `rgba(${t},${t},${t},.35)`;
    g.beginPath();
    g.arc(Math.random() * n, Math.random() * n, 0.6 + Math.random() * 2.4, 0, 7);
    g.fill();
  }
  const t = new CanvasTexture(c);
  t.wrapS = t.wrapT = RepeatWrapping;
  t.repeat.set(3, 3);
  return t;
}
let M;
function materiais() {
  const bumpMap = texturaMassa();
  const m = (color, extra) =>
    new MeshStandardMaterial({ color, roughness: 0.88, bumpMap, bumpScale: 1.6, ...extra });
  M = {
    pelo: m("#4f7444"),
    mel: m("#f4c13d"),
    melEsc: m("#e0a92a"),
    melOrelha: m("#d9962a"),
    camisa: m("#d8262b"),
    camisaEsc: m("#b31d22"),
    peloEsc: m("#3f6639"),
    orelha: m("#375a33"),
    nariz: m("#35241d"),
    branco: m("#fbf3e2", { roughness: 0.5, bumpScale: 0 }),
    preto: m("#1c1411", { roughness: 0.25, bumpScale: 0 }),
    touca: m("#f3e6c8"),
    bigode: m("#a9bf8d", { bumpScale: 0 }),
    barro: m("#c4603a"),
    barroEsc: m("#9e4426"),
    madeira: m("#b9763f"),
    sopa: m("#e0a136", { roughness: 0.4 }),
    cenoura: m("#e57a2c"),
    folha: m("#6aa04f"),
    tomate: m("#d2352c"),
    papel: m("#fffcf6"),
    juta: m("#e3c08d"),
    anil: m("#2c4da8"),
    girassol: m("#f2b630"),
    rosa: m("#e2577b"),
    loiro: m("#f0c552"),
    castanho: m("#3d2115"),
    escuro: m("#33211a"),
    cinza: m("#777c83"),
    cinzaEsc: m("#4b5057"),
    camiseta: m("#9fd0ef"),
    camisetaEsc: m("#79b6de"),
    roupaPreta: m("#232026"),
    roupaPretaEsc: m("#141216"),
    caqui: m("#c4a27c"),
    caquiEsc: m("#a7845e"),
    jaquetaBege: m("#d8c09a", { side: DoubleSide }),
    jaquetaBegeEsc: m("#bfa47a"),
    couro: m("#18151a", { roughness: 0.3, bumpScale: 0.2 }),
    terra: m("#5a3822"),
    broto: m("#8fd14f"),
    careca: m("#6f9c5e", { roughness: 0.2, bumpScale: 0 }),
    brilho: m("#eaf7dc", { roughness: 0.3, bumpScale: 0 }),
    prata: m("#dfe3e8", { roughness: 0.25, metalness: 0.35, bumpScale: 0 }),
    marinho: m("#1b2740", { bumpScale: 0 }),
    roupaMarinho: m("#1f2d52"),
    roupaMarinhoEsc: m("#152040"),
    vinho: m("#7b1e2e"),
    vinhoEsc: m("#5c1421"),
    sola: m("#e4e0d8", { roughness: 0.6, bumpScale: 0 }),
    capacete: m("#d8262b", { roughness: 0.35, bumpScale: 0.3 }),
    viseira: m("#25313f", { roughness: 0.12, metalness: 0.4, bumpScale: 0 }),
    jaqueta: m("#2b3a57"),
    jaquetaEsc: m("#1e2a40"),
    refletivo: m("#f2b630", { roughness: 0.3, emissive: "#6b4a00", bumpScale: 0 }),
    bag: m("#f2b630"),
    bagEsc: m("#c88d14"),
    lente: m("#eaf4ff", {
      transparent: true,
      opacity: 0.1,
      roughness: 0.1,
      bumpScale: 0,
      depthWrite: false,
    }),
    vapor: m("#ffffff", { transparent: true, opacity: 0.5, bumpScale: 0, depthWrite: false }),
  };
}
const malha = (geo, mat, x = 0, y = 0, z = 0) => {
  const o = new Mesh(geo, mat);
  o.position.set(x, y, z);
  o.castShadow = !mat.transparent;
  o.receiveShadow = !mat.transparent;
  return o;
};
const torno = (pts, seg = 32, suave = true) => {
  const p = pts.map(([r, y]) => new Vector2(r, y));
  const c = suave ? new SplineCurve(p).getPoints(28) : p;
  c.forEach((q) => (q.x = Math.max(0, q.x)));
  return new LatheGeometry(c, seg);
};
const bola = (r, sx = 1, sy = 1, sz = 1) => new SphereGeometry(r, 22, 16).scale(sx, sy, sz);
const tubo = (pts, r, seg = 24, afina = 0) => {
  const curva = new CatmullRomCurve3(pts),
    lados = 10;
  const g = new TubeGeometry(curva, seg, r, lados);
  if (afina) {
    const p = g.attributes.position;
    for (let i = 0; i <= seg; i++) {
      const c = curva.getPointAt(i / seg),
        k = 1 - afina * (i / seg);
      for (let j = 0; j <= lados; j++) {
        const n = i * (lados + 1) + j;
        p.setXYZ(
          n,
          c.x + (p.getX(n) - c.x) * k,
          c.y + (p.getY(n) - c.y) * k,
          c.z + (p.getZ(n) - c.z) * k,
        );
      }
    }
    g.computeVertexNormals();
  }
  return g;
};

/* Geometrias criadas uma vez e reaproveitadas por todos os ratinhos. */
let G;
const CABECA = [
  [0, -0.47],
  [0.26, -0.4],
  [0.44, -0.18],
  [0.48, 0.04],
  [0.42, 0.26],
  [0.29, 0.48],
  [0.19, 0.66],
  [0.13, 0.8],
  [0, 0.87],
];
function geometrias() {
  const rosto = (z, ang) => {
    let i = CABECA.findIndex((p) => p[1] >= z);
    const [r0, z0] = CABECA[i - 1],
      [r1, z1] = CABECA[i];
    const r = mistura(r0, r1, (z - z0) / (z1 - z0)) + 0.012;
    return v(Math.cos(ang) * r, Math.sin(ang) * r, z);
  };
  G = {
    rosto,
    corpo: torno([
      [0, 0.2],
      [0.34, 0.24],
      [0.53, 0.48],
      [0.54, 0.7],
      [0.44, 0.98],
      [0.31, 1.24],
      [0.2, 1.4],
      [0, 1.44],
    ]),
    cabeca: torno(CABECA).rotateX(Math.PI / 2),
    nariz: bola(0.125, 1.1, 0.95, 0.9),
    orelha: torno([
      [0, -0.09],
      [0.26, -0.09],
      [0.38, -0.01],
      [0.375, 0.07],
      [0.31, 0.07],
      [0.22, 0.0],
      [0, -0.02],
    ]).rotateX(Math.PI / 2),
    olho: bola(0.13, 0.95, 1.12, 0.8),
    pupila: bola(0.064, 1, 1.15, 0.6),
    brilho: bola(0.018),
    bigode: new CylinderGeometry(0.007, 0.011, 0.34, 5).rotateZ(Math.PI / 2).translate(0.17, 0, 0),
    boca: [1, -1].map((l) =>
      tubo(
        [
          rosto(0.79, -Math.PI / 2),
          rosto(0.68, -Math.PI / 2 + l * 0.55),
          rosto(0.54, -Math.PI / 2 + l * 0.95),
          rosto(0.42, -Math.PI / 2 + l * 1.25),
        ],
        0.013,
        14,
      ),
    ),
    faixa: new CylinderGeometry(0.34, 0.33, 0.3, 28),
    fita: new CylinderGeometry(0.352, 0.347, 0.1, 28),
    gomo: bola(0.25),
    gomao: bola(0.32),
    braco: new CapsuleGeometry(0.105, 0.24, 5, 12).translate(0, -0.14, 0),
    antebraco: new CapsuleGeometry(0.095, 0.22, 5, 12).translate(0, -0.13, 0),
    mao: bola(0.135),
    perna: new CapsuleGeometry(0.15, 0.14, 5, 12).translate(0, -0.1, 0),
    pe: bola(0.2, 0.9, 0.55, 1.45),
    rabo: tubo(
      [
        v(0, 0.36, -0.36),
        v(0, 0.24, -0.72),
        v(0.02, 0.36, -1.08),
        v(0.05, 0.75, -1.22),
        v(0.07, 1.06, -1.04),
        v(0.07, 1.04, -0.78),
        v(0.06, 0.82, -0.78),
        v(0.05, 0.8, -0.92),
      ],
      0.085,
      46,
      0.55,
    ),
    lenco: new TorusGeometry(0.29, 0.075, 10, 26).rotateX(Math.PI / 2),
    no: bola(0.085, 1, 0.8, 0.8),
    ponta: new CapsuleGeometry(0.05, 0.12, 4, 8),
  };
}

/* ---------- adereços ---------- */
function colher(c = 0.75) {
  const g = new Group();
  g.add(
    malha(new CapsuleGeometry(0.035, c, 4, 8), M.madeira),
    malha(bola(0.11, 1, 1.35, 0.5), M.madeira, 0, -c / 2 - 0.1, 0),
  );
  return g;
}
const cenoura = (x, y, z, r) => {
  const g = new Group();
  const c = malha(
    torno(
      [
        [0, -0.3],
        [0.05, -0.2],
        [0.09, 0.05],
        [0.07, 0.12],
        [0, 0.14],
      ],
      14,
    ),
    M.cenoura,
  );
  g.add(c);
  [-0.35, 0, 0.35].forEach((a) => {
    const f = malha(bola(0.05, 0.6, 2.2, 0.6), M.folha, Math.sin(a) * 0.1, 0.22, 0);
    f.rotation.z = -a;
    g.add(f);
  });
  g.position.set(x, y, z);
  g.rotation.set(Math.PI, 0, 0);
  g.rotation.x = 0;
  g.rotation.z = r;
  return g;
};
const ADERECOS = {
  panela(r) {
    const p = new Group();
    p.add(
      malha(
        torno(
          [
            [0, 0],
            [0.42, 0],
            [0.56, 0.12],
            [0.6, 0.36],
            [0.54, 0.58],
            [0.6, 0.64],
            [0.58, 0.69],
            [0.5, 0.68],
            [0.48, 0.55],
            [0, 0.54],
          ],
          36,
          false,
        ),
        M.barro,
      ),
    );
    [-1, 1].forEach((l) =>
      p.add(malha(new TorusGeometry(0.13, 0.05, 10, 18), M.barro, l * 0.64, 0.42, 0)),
    );
    p.add(malha(new CylinderGeometry(0.5, 0.5, 0.03, 30), M.sopa, 0, 0.59, 0));
    for (let i = 0; i < 11; i++) {
      const a = i * 2.4,
        d = 0.1 + (i % 4) * 0.1;
      p.add(
        malha(
          bola(0.05, 1, 0.6, 1),
          [M.cenoura, M.folha, M.tomate][i % 3],
          Math.cos(a) * d,
          0.61,
          Math.sin(a) * d,
        ),
      );
    }
    const vapor = [-0.16, 0.16].map((x, i) => {
      const t = malha(
        tubo([v(0, 0, 0), v(0.1, 0.22, 0), v(-0.08, 0.46, 0), v(0.05, 0.75, 0)], 0.05, 20, 0.8),
        M.vapor,
        x,
        0.75,
        -0.1 * i,
      );
      p.add(t);
      return t;
    });
    p.position.set(0, 0, 1.12);
    const giro = new Group();
    giro.position.set(0.02, 1.12, 0.78);
    const c = colher(0.62);
    c.position.y = -0.3;
    giro.add(c);
    r.raiz.add(p, giro);
    return (t) => {
      giro.rotation.set(-0.42 + Math.sin(t * 2.6) * 0.16, 0, Math.cos(t * 2.6) * 0.22);
      vapor.forEach((o, i) => {
        o.scale.set(1 + Math.sin(t * 1.4 + i) * 0.25, 0.9 + Math.sin(t * 0.9 + i * 2) * 0.15, 1);
        o.rotation.y = t * 0.5 + i;
      });
    };
  },
  tampa(r) {
    const g = new Group();
    g.add(
      malha(
        torno(
          [
            [0, 0.13],
            [0.3, 0.1],
            [0.52, 0],
            [0.56, -0.04],
            [0.5, -0.06],
            [0, 0.04],
          ],
          34,
        ).rotateX(Math.PI / 2),
        M.papel,
      ),
    );
    g.add(malha(new TorusGeometry(0.53, 0.04, 8, 40), M.anil, 0, 0, -0.03));
    g.add(malha(bola(0.11), M.anil, 0, 0, 0.2));
    g.position.set(0.3, 0.86, 0.76);
    r.raiz.add(g);
    const c = colher(0.8);
    c.rotation.z = Math.PI;
    c.position.set(0, -0.36, 0.06);
    r.bracos[0].mao.add(c);
  },
  placa(r) {
    const g = new Group();
    g.add(malha(new CylinderGeometry(0.045, 0.05, 2.3, 10), M.madeira, 0, 1.15, 0));
    const seta = new Shape();
    [
      [-0.45, -0.14],
      [0.3, -0.14],
      [0.52, 0],
      [0.3, 0.14],
      [-0.45, 0.14],
    ].forEach(([x, y], i) => seta[i ? "lineTo" : "moveTo"](x, y));
    const geo = new ExtrudeGeometry(seta, {
      depth: 0.06,
      bevelSize: 0.02,
      bevelThickness: 0.02,
      bevelSegments: 2,
    });
    const a = malha(geo, M.girassol, 0.08, 2.06, 0),
      b = malha(geo, M.anil, -0.08, 1.68, 0.06);
    b.rotation.y = Math.PI;
    g.add(a, b);
    g.position.set(-1.06, 0, 0.16);
    r.raiz.add(g);
  },
  livro(r) {
    const g = new Group();
    [-1, 1].forEach((l) => {
      const capa = malha(
        new CapsuleGeometry(0.03, 0.5, 2, 6).scale(7.4, 1, 1),
        M.barroEsc,
        l * 0.22,
        0,
        0,
      );
      const folhas = malha(
        new CapsuleGeometry(0.03, 0.43, 2, 6).scale(6.6, 1, 1.3),
        M.papel,
        l * 0.21,
        0,
        -0.035,
      );
      capa.rotation.y = folhas.rotation.y = l * 0.3;
      g.add(capa, folhas);
    });
    g.position.set(0, 1.0, 0.82);
    g.rotation.x = 0.75;
    r.raiz.add(g);
  },
  lupa(r) {
    const g = new Group();
    g.add(malha(new TorusGeometry(0.25, 0.045, 10, 28), M.girassol, 0, 0.42, 0));
    const lente = malha(
      new CylinderGeometry(0.24, 0.24, 0.02, 24).rotateX(Math.PI / 2),
      M.vapor,
      0,
      0.42,
      0,
    );
    g.add(lente, malha(new CapsuleGeometry(0.045, 0.3, 4, 8), M.madeira, 0, 0, 0));
    g.rotation.x = Math.PI * 0.78;
    r.bracos[1].mao.add(g);
  },
  sacola(r) {
    const g = new Group();
    g.add(
      malha(
        torno(
          [
            [0, -0.62],
            [0.2, -0.62],
            [0.26, -0.5],
            [0.29, -0.14],
            [0.25, -0.14],
            [0, -0.2],
          ],
          22,
          false,
        ),
        M.juta,
      ),
    );
    g.add(malha(new TorusGeometry(0.17, 0.022, 8, 20, Math.PI), M.madeira, 0, -0.15, 0));
    g.add(
      malha(bola(0.11), M.tomate, -0.1, -0.1, 0.08),
      cenoura(0.1, -0.06, 0.06, -0.3),
      cenoura(0.02, -0.04, -0.1, 0.25),
    );
    r.bracos[0].mao.add(g);
    return (t, rato) => {
      const a = rato.bracos[0];
      g.rotation.x = -(a.ombro.rotation.x + a.cotovelo.rotation.x) + Math.sin(t * 4) * 0.07;
    };
  },
  /* Agronomia: enxada em uma mão e muda com torrão na outra. */
  agronomia(r) {
    const enxada = new Group();
    const corte = new Shape();
    corte.moveTo(-0.09, 0);
    corte.lineTo(0.09, 0).lineTo(0.24, -0.4).quadraticCurveTo(0, -0.48, -0.24, -0.4);
    const lamina = malha(
      new ExtrudeGeometry(corte, { depth: 0.03, bevelEnabled: false }),
      M.cinza,
      0,
      2.24,
      0.14,
    );
    lamina.rotation.x = -0.45;
    enxada.add(
      malha(new CylinderGeometry(0.04, 0.045, 2.3, 10), M.madeira, 0, 1.15, 0),
      malha(new CylinderGeometry(0.07, 0.07, 0.14, 12), M.cinzaEsc, 0, 2.24, 0),
      malha(tubo([v(0, 2.26, 0), v(0, 2.3, 0.1), v(0, 2.2, 0.16)], 0.035), M.cinzaEsc),
      lamina,
    );
    enxada.position.set(-1.14, 0, 0.18);
    enxada.rotation.y = 0.12;
    const muda = new Group();
    muda.add(
      malha(bola(0.17, 1.1, 0.75, 1), M.terra, 0, 0.17, 0),
      malha(tubo([v(0, 0.2, 0), v(0.02, 0.4, 0), v(0, 0.58, 0)], 0.024), M.folha),
    );
    [
      [-1, 0.42, 0.95],
      [1, 0.48, 0.95],
      [-1, 0.6, 0.5],
      [1, 0.62, 0.5],
    ].forEach(([l, y, abre]) => {
      const folha = malha(bola(0.13, 0.55, 1.2, 0.25), M.broto, l * Math.sin(abre) * 0.13, y, 0.02);
      folha.rotation.z = -l * abre;
      muda.add(folha);
    });
    muda.position.set(0.56, 0.98, 0.72);
    r.raiz.add(enxada, muda);
  },
  prato(r) {
    const g = new Group();
    g.add(
      malha(
        torno(
          [
            [0, 0],
            [0.3, 0.01],
            [0.52, 0.1],
            [0.5, 0.13],
            [0.3, 0.06],
            [0, 0.05],
          ],
          32,
        ),
        M.papel,
      ),
    );
    g.add(
      malha(bola(0.2, 1, 0.55, 1), M.touca, -0.1, 0.1, 0),
      malha(bola(0.15, 1, 0.6, 1), M.barroEsc, 0.15, 0.1, 0.1),
    );
    g.add(
      malha(bola(0.13, 1, 0.8, 1), M.folha, 0.12, 0.12, -0.14),
      malha(bola(0.07), M.tomate, 0.0, 0.15, 0.19),
    );
    g.position.set(0, 1.0, 0.86);
    r.raiz.add(g);
  },
  /* Físico: halteres nas duas mãos, rosca alternada e bíceps que incham. */
  halteres(r) {
    const peso = () => {
      const g = new Group();
      g.add(malha(new CylinderGeometry(0.035, 0.035, 0.5, 10).rotateZ(Math.PI / 2), M.cinzaEsc));
      [-1, 1].forEach((l) =>
        g.add(
          malha(
            new CylinderGeometry(0.13, 0.13, 0.09, 18).rotateZ(Math.PI / 2),
            M.cinza,
            l * 0.2,
            0,
            0,
          ),
        ),
      );
      g.position.set(0, -0.1, 0.05);
      return g;
    };
    const biceps = r.bracos.map((b) => {
      const m = malha(bola(0.13, 1, 1.1, 1), M.pelo, 0, -0.15, 0.07);
      b.ombro.add(m);
      b.mao.add(peso());
      return m;
    });
    return (t, rato) =>
      rato.bracos.forEach((b, i) => {
        const sobe = (Math.sin(t * 3.2 + i * Math.PI) + 1) / 2;
        b.cotovelo.rotation.x = -0.3 - sobe * 1.75;
        biceps[i].scale.setScalar(1 + sobe * 0.45);
      });
  },
  /* Cultural: chapéu de palha, cuia de feijão nas mãos e um gingado de forró. */
  cultural(r) {
    r.touca.visible = false;
    const chapeu = new Group();
    chapeu.add(
      malha(new CylinderGeometry(0.86, 0.9, 0.04, 32), M.juta),
      malha(new CylinderGeometry(0.32, 0.4, 0.3, 24), M.juta, 0, 0.16, 0),
      malha(new CylinderGeometry(0.405, 0.405, 0.08, 24), M.barro, 0, 0.06, 0),
    );
    // Assentado na cabeça; as orelhas tombam para fora e ficam por baixo da aba.
    chapeu.position.set(0, 0.5, -0.02);
    r.orelhas.forEach((o) => {
      const l = Math.sign(o.position.x);
      o.position.y = 0.24;
      o.rotation.z = -l * 0.85;
    });
    chapeu.rotation.x = -0.12;
    r.cabeca.add(chapeu);
    const cuia = new Group();
    cuia.add(
      malha(
        torno(
          [
            [0, -0.12],
            [0.22, -0.1],
            [0.34, 0.02],
            [0.36, 0.12],
            [0.33, 0.12],
          ],
          28,
        ),
        M.madeira,
      ),
      malha(new CylinderGeometry(0.32, 0.32, 0.03, 24), M.escuro, 0, 0.09, 0),
      malha(bola(0.08, 1, 0.5, 1), M.branco, -0.12, 0.11, 0.05),
      malha(bola(0.06, 1, 0.6, 1), M.folha, 0.1, 0.11, -0.06),
      malha(bola(0.05), M.tomate, 0.06, 0.12, 0.12),
    );
    cuia.position.set(0, 1.0, 0.86);
    r.raiz.add(cuia);
    return (t, rato) => {
      if (rato.andando > 0.1) return;
      const g = Math.sin(t * 4);
      rato.raiz.rotation.z = g * 0.08;
      rato.raiz.position.y += Math.abs(Math.cos(t * 4)) * 0.06 * rato.s;
      chapeu.rotation.z = -g * 0.12;
      cuia.rotation.y = t * 0.6;
    };
  },
  /* Personalização: monta a tigela com o que gosta e um coração sobe a cada escolha. */
  favorito(r) {
    const tigela = new Group();
    tigela.add(
      malha(
        torno(
          [
            [0, -0.12],
            [0.22, -0.1],
            [0.34, 0.02],
            [0.36, 0.12],
            [0.33, 0.12],
          ],
          28,
        ),
        M.branco,
      ),
      malha(new CylinderGeometry(0.32, 0.32, 0.03, 24), M.escuro, 0, 0.09, 0),
    );
    const cores = [M.tomate, M.folha, M.girassol, M.barro];
    const itens = cores.map((mat, i) => {
      const a = (i / cores.length) * Math.PI * 2;
      const o = malha(bola(0.07), mat, Math.cos(a) * 0.16, 0.12, Math.sin(a) * 0.16);
      tigela.add(o);
      return o;
    });
    tigela.position.set(0, 1.0, 0.86);
    const coracao = new Group();
    coracao.add(
      malha(bola(0.07), M.rosa, -0.055, 0.03, 0),
      malha(bola(0.07), M.rosa, 0.055, 0.03, 0),
      malha(new CylinderGeometry(0.1, 0, 0.14, 16).rotateY(Math.PI / 4), M.rosa, 0, -0.06, 0),
    );
    r.raiz.add(tigela, coracao);
    return (t, rato) => {
      const c = (t * 0.6) % 1;
      const n = Math.floor(t * 0.6) % (itens.length + 1);
      itens.forEach((o, i) => o.scale.setScalar(i < n ? 1 : 0.001));
      coracao.visible = rato.andando < 0.1;
      coracao.position.set(0, 1.25 + c * 0.9, 0.86);
      coracao.rotation.y = Math.sin(t * 3) * 0.5;
      coracao.scale.setScalar(c < 0.15 ? c / 0.15 : c > 0.8 ? (1 - c) / 0.2 : 1);
      tigela.rotation.y = t * 0.4;
    };
  },
};

/* ---------- traços da turma da abertura ---------- */
const LADOS = [-1, 1];
const retangulo = (Forma, w, h, r) => {
  const f = new Forma();
  f.moveTo(-w + r, -h);
  f.lineTo(w - r, -h).quadraticCurveTo(w, -h, w, -h + r);
  f.lineTo(w, h - r).quadraticCurveTo(w, h, w - r, h);
  f.lineTo(-w + r, h).quadraticCurveTo(-w, h, -w, h - r);
  f.lineTo(-w, -h + r).quadraticCurveTo(-w, -h, -w + r, -h);
  return f;
};
/* Couro cabeludo: calota um pouco maior que a cabeça, inclinada para trás. */
const calota = (mat, abre = 1.1) => {
  const o = malha(new SphereGeometry(0.5, 28, 14, 0, Math.PI * 2, 0, abre), mat, 0, 0.03, -0.03);
  o.rotation.x = -0.45;
  return o;
};
/* Mechas que descem do alto da cabeça, pela frente das orelhas e por trás, até a altura `fim`. */
const mechas = (mat, fim, onda) =>
  LADOS.flatMap((l) =>
    [0.24, 0.12, 0, -0.14, -0.28].map((z, i) => {
      const pts = [v(l * 0.1, 0.52, z * 0.7), v(l * 0.34, 0.4, z)];
      for (let k = 0; k <= 6; k++) {
        const ida = k / 6;
        pts.push(
          v(
            l * (0.46 + Math.sin(ida * 11 + i) * onda),
            mistura(0.22, fim, ida),
            z + Math.cos(ida * 11 + i) * onda,
          ),
        );
      }
      const mecha = malha(tubo(pts, 0.085, 40, 0.35), mat);
      mecha.add(malha(bola(0.056), mat, ...pts.at(-1).toArray()));
      return mecha;
    }),
  );
const TRACOS = {
  oculosQuadrado(r) {
    const aro = retangulo(Shape, 0.175, 0.15, 0.04);
    aro.holes.push(retangulo(Path, 0.145, 0.12, 0.025));
    const geo = new ExtrudeGeometry(aro, { depth: 0.03, bevelEnabled: false });
    const g = new Group();
    LADOS.forEach((l) =>
      g.add(
        malha(geo, M.preto, l * 0.2, 0, 0),
        malha(new PlaneGeometry(0.29, 0.24), M.lente, l * 0.2, 0, 0.01),
        malha(
          tubo([v(l * 0.37, 0.06, 0.01), v(l * 0.37, 0.06, -0.2), v(l * 0.36, 0.04, -0.45)], 0.018),
          M.preto,
        ),
      ),
    );
    g.add(
      malha(tubo([v(-0.04, 0.03, 0.02), v(0, 0.045, 0.03), v(0.04, 0.03, 0.02)], 0.017), M.preto),
    );
    g.position.set(0, 0.36, 0.5);
    g.rotation.x = -0.12;
    r.cabeca.add(g);
  },
  /* Armação de metal com fio só em cima, lente estreita, mola na haste e ponteira escura. */
  oculosEsportivo(r) {
    const g = new Group();
    const lente = new ShapeGeometry(retangulo(Shape, 0.17, 0.1, 0.045));
    LADOS.forEach((l) => {
      const p = (x, y, z) => v(l * x, y, z);
      g.add(
        malha(lente, M.lente, l * 0.21, -0.01, 0),
        malha(
          tubo(
            [
              p(0.045, -0.04, 0.02),
              p(0.05, 0.07, 0.02),
              p(0.2, 0.1, 0.02),
              p(0.37, 0.075, 0),
              p(0.39, -0.03, -0.01),
            ],
            0.02,
            40,
          ),
          M.prata,
        ),
        malha(tubo([p(0.38, 0.05, 0), p(0.45, 0.05, -0.07), p(0.47, 0.04, -0.2)], 0.036), M.prata),
        malha(tubo([p(0.47, 0.04, -0.18), p(0.47, 0.05, -0.36)], 0.022), M.prata),
        malha(tubo([p(0.47, 0.05, -0.34), p(0.47, 0.02, -0.58)], 0.034), M.marinho),
      );
      for (let i = 0; i < 4; i++)
        g.add(
          malha(new TorusGeometry(0.03, 0.009, 6, 12), M.prata, l * 0.47, 0.045, -0.22 - i * 0.03),
        );
    });
    g.add(
      malha(tubo([v(-0.05, 0.03, 0.02), v(0, 0.05, 0.04), v(0.05, 0.03, 0.02)], 0.024), M.prata),
    );
    g.position.set(0, 0.36, 0.5);
    g.rotation.x = -0.12;
    r.cabeca.add(g);
  },
  loira(r) {
    r.cabeca.add(calota(M.loiro), ...mechas(M.loiro, -0.58, 0));
    r.touca.position.y = 0.58;
  },
  ondulado(r) {
    r.cabeca.add(calota(M.castanho), ...mechas(M.castanho, -0.38, 0.06));
    r.touca.position.y = 0.58;
  },
  cacheado(r) {
    r.cabeca.add(calota(M.escuro));
    for (let i = 0; i < 46; i++) {
      // Espiral do alto até a linha das orelhas, mais baixa atrás do que na testa.
      const a = i * 2.4,
        frente = Math.max(0, Math.sin(a)),
        desce = mistura(0.55, mistura(1.75, 1, frente), i / 45);
      const cacho = malha(
        new TorusGeometry(0.062, 0.042, 8, 14),
        M.escuro,
        Math.sin(desce) * Math.cos(a) * 0.52,
        0.04 + Math.cos(desce) * 0.54,
        -0.06 + Math.sin(desce) * Math.sin(a) * 0.48,
      );
      cacho.rotation.set(i, i * 1.7, 0);
      r.cabeca.add(cacho);
    }
    r.touca.position.set(0, 0.64, -0.12);
  },
  /* Cocuruto liso e lustroso, sem nenhum cabelo; a touca vai na mão para a careca aparecer. */
  careca(r) {
    r.cabeca.add(malha(bola(0.39, 1, 1.08, 1), M.careca, 0, 0.34, -0.02));
    const brilho = malha(bola(0.075, 1.5, 0.22, 0.7), M.brilho, -0.13, 0.7, 0.12);
    brilho.rotation.set(0.45, 0, 0.36);
    r.cabeca.add(brilho, malha(bola(0.022), M.brilho, 0.02, 0.725, 0.14));
    r.touca.position.set(0, 0.8, 0.86);
    r.touca.rotation.x = 0.1;
    r.touca.scale.setScalar(0.75);
    r.raiz.add(r.touca);
  },
  /* Barba por fazer: pontinhos espalhados no queixo, nas bochechas e no bigode. */
  barba(r) {
    const N = 420,
      fios = new InstancedMesh(new SphereGeometry(0.011, 6, 5), M.escuro, N),
      m = new Matrix4();
    for (let i = 0; i < N; i++) {
      // Acaso calculado: espalha sem formar fileiras e sai igual em toda abertura.
      const z = mistura(0.12, 0.74, (i + 0.5) / N),
        acaso = Math.abs(Math.sin(i * 12.9898) * 43758.5453) % 1,
        ang = acaso * 2 - 1;
      const p = G.rosto(z, -Math.PI / 2 + ang * 1.5);
      fios.setMatrixAt(i, m.makeTranslation(p.x * 0.985, p.y * 0.985, p.z));
    }
    r.cabeca.add(fios);
  },
  topete(r) {
    r.cabeca.add(calota(M.escuro, 1));
    [-0.18, -0.09, 0, 0.09, 0.18].forEach((x, i) => {
      const cai = Math.abs(i - 2) * 0.015;
      r.cabeca.add(
        malha(
          tubo(
            [
              v(x, 0.44, 0.14),
              v(x, 0.53, 0.27),
              v(x + 0.04, 0.6 - cai, 0.33),
              v(x + 0.11, 0.62 - cai, 0.27),
            ],
            0.08,
            24,
            0.5,
          ),
          M.escuro,
        ),
      );
    });
    r.touca.position.set(0, 0.5, -0.2);
    r.touca.rotation.x = -0.3;
  },
  /* Boné de seis gomos: costuras, botão, ilhoses, carneira e aba curva pespontada. */
  bone(r) {
    const R = 0.47,
      H = 0.5,
      FIM = 1.36;
    const copa = (a, b, k = 1) =>
      v(Math.sin(b) * Math.sin(a) * R * k, Math.cos(b) * H * k, Math.sin(b) * Math.cos(a) * R * k);
    const base = copa(0, FIM);
    // Ponto da aba: `lado` vai de -1 a 1 e `t` da copa (0) até a ponta (1).
    const aba = (lado, t) => {
      const a = lado * 1.12,
        x = Math.sin(a) * base.z * (1 + t * 0.06);
      return v(
        x,
        base.y + 0.06 - x * x * 0.55 - t * 0.1,
        Math.cos(a) * base.z - 0.02 + t * 0.46 * Math.cos(lado * 1.42) ** 0.6,
      );
    };
    const geoAba = new BoxGeometry(2, 0.032, 1, 36, 1, 10);
    const pos = geoAba.attributes.position;
    for (let i = 0; i < pos.count; i++) {
      const q = aba(pos.getX(i), pos.getZ(i) + 0.5);
      pos.setXYZ(i, q.x, q.y + pos.getY(i), q.z);
    }
    geoAba.computeVertexNormals();
    const g = new Group();
    g.add(
      malha(new SphereGeometry(1, 40, 20, 0, Math.PI * 2, 0, FIM).scale(R, H, R), M.cinza),
      malha(geoAba, M.cinza),
      malha(bola(0.04, 1, 0.55, 1), M.cinzaEsc, 0, H + 0.005, 0),
      malha(new TorusGeometry(base.z, 0.016, 8, 44).rotateX(Math.PI / 2), M.cinzaEsc, 0, base.y, 0),
    );
    for (let i = 0; i < 6; i++) {
      const a = (i * Math.PI) / 3;
      const costura = Array.from({ length: 9 }, (_, k) => copa(a, 0.04 + (k / 8) * (FIM - 0.04)));
      const ilhos = malha(new TorusGeometry(0.018, 0.007, 6, 14), M.cinzaEsc);
      ilhos.position.copy(copa(a + Math.PI / 6, 0.62, 1.005));
      ilhos.lookAt(copa(a + Math.PI / 6, 0.62, 2));
      g.add(malha(tubo(costura, 0.008, 24), M.cinzaEsc), ilhos);
    }
    [0.45, 0.65, 0.85].forEach((t) => {
      const pesponto = Array.from({ length: 15 }, (_, k) => {
        const q = aba(((k - 7) / 7) * 0.93, t);
        q.y += 0.015;
        return q;
      });
      g.add(malha(tubo(pesponto, 0.005, 40), M.cinzaEsc));
    });
    r.touca.clear();
    r.touca.add(g);
    r.touca.position.set(0, 0.44, -0.02);
    r.touca.rotation.x = -0.08;
  },
  /* Ursinho do mel: pelo amarelo, sem touca, só uma camisetinha vermelha curta. */
  pooh(r) {
    const troca = { pelo: M.mel, peloEsc: M.melEsc, orelha: M.melOrelha, bigode: M.melEsc };
    const de = new Map(Object.entries(troca).map(([k, v]) => [M[k], v]));
    r.raiz.traverse((o) => {
      if (o.material && de.has(o.material)) o.material = de.get(o.material);
    });
    r.touca.visible = false;
    r.corpo.add(
      malha(
        torno([
          [0.5, 0.66],
          [0.555, 0.72],
          [0.46, 0.98],
          [0.33, 1.24],
          [0.22, 1.37],
        ]),
        M.camisa,
      ),
      malha(new TorusGeometry(0.22, 0.05, 10, 28).rotateX(Math.PI / 2), M.camisaEsc, 0, 1.36, 0.02),
    );
    r.bracos.forEach(({ ombro }) => ombro.add(malha(bola(0.17), M.camisa, 0, -0.04, 0)));
  },
  /* Regata de gola alta e calça, as duas azul-marinho: ombros e braços ficam de fora. */
  regataGolaAlta(r) {
    r.corpo.add(
      malha(
        torno([
          [0.53, 0.56],
          [0.565, 0.62],
          [0.56, 0.72],
          [0.46, 0.98],
          [0.33, 1.2],
          [0.3, 1.26],
        ]),
        M.roupaMarinho,
      ),
      // Gola alta: canudo largo saindo por baixo do queixo, com a dobra por cima.
      malha(new CylinderGeometry(0.335, 0.37, 0.2, 28), M.roupaMarinho, 0, 1.21, 0.02),
      malha(
        new TorusGeometry(0.33, 0.065, 10, 28).rotateX(Math.PI / 2),
        M.roupaMarinhoEsc,
        0,
        1.3,
        0.02,
      ),
      // Calça: quadril com cós e as pernas cobertas até o tornozelo.
      malha(
        torno([
          [0, 0.17],
          [0.36, 0.21],
          [0.53, 0.42],
          [0.56, 0.55],
        ]),
        M.roupaMarinho,
      ),
      malha(
        new TorusGeometry(0.55, 0.04, 8, 40).rotateX(Math.PI / 2),
        M.roupaMarinhoEsc,
        0,
        0.555,
        0,
      ),
    );
    r.pernas.forEach((g) => (g.children[0].material = M.roupaMarinho));
  },
  /* Regata preta por baixo de uma jaqueta bege aberta de manga curta, calça preta e tênis branco. */
  jaquetaBege(r) {
    const aberta = (pts, folga) =>
      new LatheGeometry(
        new SplineCurve(pts.map(([x, y]) => new Vector2(x, y))).getPoints(28),
        32,
        folga,
        Math.PI * 2 - folga * 2,
      );
    r.corpo.add(
      // Regata: decote redondo, ombros de fora.
      malha(
        torno([
          [0.555, 0.54],
          [0.565, 0.62],
          [0.56, 0.72],
          [0.46, 0.98],
          [0.33, 1.2],
          [0.27, 1.27],
        ]),
        M.roupaPreta,
      ),
      // Jaqueta aberta na frente, por cima da regata.
      malha(
        aberta(
          [
            [0.58, 0.6],
            [0.59, 0.72],
            [0.495, 0.98],
            [0.365, 1.2],
            [0.3, 1.29],
          ],
          0.42,
        ),
        M.jaquetaBege,
      ),
      malha(
        new TorusGeometry(0.585, 0.035, 8, 40, Math.PI * 2 - 0.84)
          .rotateZ(Math.PI / 2 + 0.42)
          .rotateX(Math.PI / 2),
        M.jaquetaBegeEsc,
        0,
        0.6,
        0,
      ),
      // Gola virada, também aberta na frente.
      malha(
        new TorusGeometry(0.3, 0.065, 10, 28, Math.PI * 2 - 1.1)
          .rotateZ(Math.PI / 2 + 0.55)
          .rotateX(Math.PI / 2),
        M.jaquetaBegeEsc,
        0,
        1.29,
        0.02,
      ),
    );
    // Manga curta com barra dobrada.
    r.bracos.forEach(({ ombro }) =>
      ombro.add(
        malha(bola(0.18), M.jaquetaBege, 0, -0.04, 0),
        malha(new CylinderGeometry(0.16, 0.155, 0.17, 20), M.jaquetaBege, 0, -0.14, 0),
        malha(new CylinderGeometry(0.162, 0.162, 0.05, 20), M.jaquetaBegeEsc, 0, -0.225, 0),
      ),
    );
    // Calça preta com cós; pernas pretas e tênis branco.
    r.corpo.add(
      malha(
        torno([
          [0, 0.17],
          [0.36, 0.21],
          [0.53, 0.42],
          [0.56, 0.55],
        ]),
        M.roupaPreta,
      ),
    );
    r.pernas.forEach((g) => {
      const [perna, pe] = g.children;
      perna.material = M.roupaPreta;
      perna.scale.set(1.08, 1, 1.08);
      pe.material = M.branco;
      g.add(malha(bola(0.205, 0.95, 0.3, 1.5), M.sola, 0, -0.355, 0.12));
    });
  },
  /* Blusa social preta de manga longa, gola e botões, com calça social marrom-clara de vinco. */
  blusaSocial(r) {
    r.corpo.add(
      malha(
        torno([
          [0.555, 0.54],
          [0.565, 0.62],
          [0.56, 0.72],
          [0.465, 0.98],
          [0.335, 1.22],
          [0.27, 1.3],
        ]),
        M.roupaPreta,
      ),
      malha(new TorusGeometry(0.27, 0.06, 10, 28).rotateX(Math.PI / 2), M.roupaPretaEsc, 0, 1.3, 0.03),
      ...[1.17, 1.05, 0.93, 0.81].map((y, i) =>
        malha(bola(0.02), M.branco, 0, y, [0.4, 0.46, 0.52, 0.565][i]),
      ),
      // Calça social: quadril com cós.
      malha(
        torno([
          [0, 0.17],
          [0.36, 0.21],
          [0.53, 0.42],
          [0.56, 0.55],
        ]),
        M.caqui,
      ),
      malha(new TorusGeometry(0.555, 0.035, 8, 40).rotateX(Math.PI / 2), M.caquiEsc, 0, 0.545, 0),
    );
    LADOS.forEach((l) => {
      const pala = malha(new BoxGeometry(0.16, 0.035, 0.12), M.roupaPretaEsc, l * 0.1, 1.3, 0.27);
      pala.rotation.set(0.5, l * 0.35, -l * 0.35);
      r.corpo.add(pala);
    });
    // Manga longa: braço e antebraço de tecido, com punho no pulso.
    r.bracos.forEach(({ ombro, cotovelo }) => {
      ombro.add(malha(bola(0.17), M.roupaPreta, 0, -0.04, 0));
      ombro.children[0].material = M.roupaPreta;
      ombro.children[0].scale.set(1.12, 1, 1.12);
      cotovelo.children[0].material = M.roupaPreta;
      cotovelo.children[0].scale.set(1.12, 1, 1.12);
      cotovelo.add(
        malha(new CylinderGeometry(0.115, 0.115, 0.06, 18), M.roupaPretaEsc, 0, -0.25, 0),
      );
    });
    // Pernas da calça com o vinco marcado na frente.
    r.pernas.forEach((g) => {
      g.children[0].material = M.caqui;
      g.children[0].scale.set(1.08, 1, 1.08);
      g.add(malha(new BoxGeometry(0.012, 0.3, 0.01), M.caquiEsc, 0, -0.1, 0.165));
    });
  },
  /* Camisa preta de manga curta, com gola e botões, e calça preta. */
  camisaPreta(r) {
    r.corpo.add(
      malha(
        torno([
          [0.555, 0.54],
          [0.565, 0.62],
          [0.56, 0.72],
          [0.465, 0.98],
          [0.335, 1.22],
          [0.27, 1.3],
        ]),
        M.roupaPreta,
      ),
      malha(new TorusGeometry(0.27, 0.06, 10, 28).rotateX(Math.PI / 2), M.roupaPretaEsc, 0, 1.3, 0.03),
      // Calça: quadril com cós.
      malha(
        torno([
          [0, 0.17],
          [0.36, 0.21],
          [0.53, 0.42],
          [0.56, 0.55],
        ]),
        M.roupaPreta,
      ),
      malha(new TorusGeometry(0.555, 0.035, 8, 40).rotateX(Math.PI / 2), M.roupaPretaEsc, 0, 0.545, 0),
      // Botões claros descendo pela frente.
      ...[1.17, 1.05, 0.93, 0.81].map((y, i) =>
        malha(bola(0.022), M.cinza, 0, y, [0.4, 0.46, 0.52, 0.565][i]),
      ),
    );
    LADOS.forEach((l) => {
      const pala = malha(new BoxGeometry(0.16, 0.035, 0.12), M.roupaPretaEsc, l * 0.1, 1.3, 0.27);
      pala.rotation.set(0.5, l * 0.35, -l * 0.35);
      r.corpo.add(pala);
    });
    r.bracos.forEach(({ ombro }) =>
      ombro.add(
        malha(bola(0.17), M.roupaPreta, 0, -0.04, 0),
        malha(new CylinderGeometry(0.15, 0.145, 0.16, 20), M.roupaPreta, 0, -0.14, 0),
        malha(new CylinderGeometry(0.15, 0.15, 0.04, 20), M.roupaPretaEsc, 0, -0.22, 0),
      ),
    );
    r.pernas.forEach((g) => {
      g.children[0].material = M.roupaPreta;
      g.children[0].scale.set(1.08, 1, 1.08);
    });
  },
  /* Polo vinho de gola e botões, calça cinza até o tornozelo e tênis branco de sola grossa. */
  poloVinho(r) {
    r.corpo.add(
      malha(
        torno([
          [0.555, 0.54],
          [0.565, 0.62],
          [0.56, 0.72],
          [0.465, 0.98],
          [0.335, 1.22],
          [0.27, 1.3],
        ]),
        M.vinho,
      ),
      // Gola dobrada e a carcela com dois botões.
      malha(new TorusGeometry(0.27, 0.06, 10, 28).rotateX(Math.PI / 2), M.vinhoEsc, 0, 1.3, 0.03),
      malha(new BoxGeometry(0.09, 0.22, 0.03), M.vinhoEsc, 0, 1.12, 0.4),
      ...[1.17, 1.07].map((y) => malha(bola(0.022), M.branco, 0, y, 0.42)),
    );
    LADOS.forEach((l) => {
      const pala = malha(new BoxGeometry(0.16, 0.035, 0.12), M.vinhoEsc, l * 0.1, 1.3, 0.27);
      pala.rotation.set(0.5, l * 0.35, -l * 0.35);
      r.corpo.add(pala);
    });
    // Manga curta com barra.
    r.bracos.forEach(({ ombro }) =>
      ombro.add(
        malha(bola(0.17), M.vinho, 0, -0.04, 0),
        malha(new CylinderGeometry(0.15, 0.145, 0.16, 20), M.vinho, 0, -0.14, 0),
        malha(new CylinderGeometry(0.15, 0.15, 0.04, 20), M.vinhoEsc, 0, -0.22, 0),
      ),
    );
    // Calça: quadril com cós; as pernas viram cinza e os pés, tênis.
    r.corpo.add(
      malha(
        torno([
          [0, 0.17],
          [0.36, 0.21],
          [0.53, 0.42],
          [0.56, 0.55],
        ]),
        M.cinza,
      ),
      malha(new TorusGeometry(0.555, 0.035, 8, 40).rotateX(Math.PI / 2), M.cinzaEsc, 0, 0.545, 0),
    );
    r.pernas.forEach((g) => {
      const [perna, pe] = g.children;
      perna.material = M.cinza;
      perna.scale.set(1.08, 1, 1.08);
      pe.material = M.branco;
      g.add(
        malha(bola(0.205, 0.95, 0.3, 1.5), M.sola, 0, -0.355, 0.12),
        malha(new BoxGeometry(0.1, 0.02, 0.12), M.cinzaEsc, 0, -0.205, 0.24),
      );
    });
  },
  /* Tronco em V, peitoral marcado e braços grossos: camiseta azul-clara, calça preta, sapato
     preto e relógio no pulso esquerdo. */
  forte(r) {
    const tronco = r.corpo.children[0];
    tronco.geometry = torno([
      [0, 0.2],
      [0.3, 0.23],
      [0.39, 0.36],
      [0.37, 0.55],
      [0.47, 0.85],
      [0.53, 1.06],
      [0.42, 1.25],
      [0.2, 1.4],
      [0, 1.44],
    ]).scale(1.02, 1, 0.8);
    r.corpo.add(
      malha(
        torno([
          [0.4, 0.44],
          [0.4, 0.55],
          [0.5, 0.85],
          [0.565, 1.06],
          [0.455, 1.25],
          [0.24, 1.38],
        ]).scale(1.02, 1, 0.8),
        M.camiseta,
      ),
      // Gola careca, só um debrum fino.
      malha(new TorusGeometry(0.25, 0.035, 10, 28).rotateX(Math.PI / 2), M.camisetaEsc, 0, 1.31, 0.03),
      // Calça: quadril por baixo da barra da camiseta.
      malha(
        torno([
          [0, 0.17],
          [0.33, 0.2],
          [0.42, 0.35],
          [0.41, 0.5],
        ]).scale(1.02, 1, 0.8),
        M.roupaPreta,
      ),
    );
    LADOS.forEach((l, i) => {
      const peito = malha(bola(0.23, 1.15, 0.62, 0.36), M.camiseta, l * 0.21, 1.06, 0.35);
      r.corpo.add(peito);

      const { ombro, cotovelo, mao } = r.bracos[i];
      ombro.position.x = l * 0.49;
      ombro.children[0].scale.set(1.28, 1, 1.28);
      cotovelo.children[0].scale.set(1.25, 1, 1.25);
      mao.children[0].scale.setScalar(1.08);
      ombro.add(
        malha(bola(0.185), M.camiseta, 0, 0, 0),
        malha(new CylinderGeometry(0.177, 0.167, 0.17, 20), M.camiseta, 0, -0.1, 0),
        malha(new CylinderGeometry(0.172, 0.172, 0.045, 20), M.camisetaEsc, 0, -0.18, 0),
        malha(bola(0.13, 1, 1.15, 1), M.pelo, 0, -0.24, 0.045),
      );
    });
    r.pernas.forEach((g) => {
      const [perna, pe] = g.children;
      perna.material = M.roupaPreta;
      perna.scale.set(1.08, 1, 1.08);
      pe.material = M.couro;
      g.add(malha(bola(0.205, 0.95, 0.28, 1.5), M.roupaPretaEsc, 0, -0.36, 0.12));
    });
    // Relógio: pulseira em volta do antebraço e o mostrador prateado virado para fora.
    const pulso = r.bracos[0].cotovelo;
    const relogio = new Group();
    relogio.position.y = -0.24;
    relogio.add(
      malha(new TorusGeometry(0.122, 0.03, 8, 24).rotateX(Math.PI / 2), M.roupaPreta),
      malha(new CylinderGeometry(0.065, 0.065, 0.035, 20).rotateZ(Math.PI / 2), M.prata, -0.14, 0, 0),
      malha(new CylinderGeometry(0.05, 0.05, 0.01, 20).rotateZ(Math.PI / 2), M.papel, -0.16, 0, 0),
    );
    pulso.add(relogio);
  },
  /* Ratoqueiro, motoboy de Ratópolis: capacete aberto com as orelhas para fora, jaqueta com faixa
     refletiva, luvas e a bag de entrega nas costas. `r.capacete(false)` tira o capacete e o põe na mão. */
  motoboy(r) {
    r.touca.visible = false;
    const casco = () => {
      const g = new Group();
      // Aberto na frente: calota inteira em cima e laterais com a janela do rosto.
      g.add(
        malha(new SphereGeometry(0.6, 32, 12, 0, Math.PI * 2, 0, 1.02), M.capacete),
        malha(
          new SphereGeometry(0.6, 32, 12, Math.PI / 2 + 1.05, Math.PI * 2 - 2.1, 1.0, 0.95),
          M.capacete,
        ),
        malha(
          new TorusGeometry(0.605, 0.035, 8, 40, Math.PI * 0.62).rotateY(Math.PI / 2),
          M.branco,
        ),
      );
      const faixa = g.children.at(-1);
      faixa.rotation.x = Math.PI * 0.18;
      // Viseira levantada: uma faixa escura logo acima da janela do rosto.
      const viseira = malha(
        new SphereGeometry(0.625, 28, 6, Math.PI / 2 - 0.95, 1.9, 0.8, 0.2),
        M.viseira,
      );
      g.add(viseira);
      // Furos por onde saem as orelhas.
      LADOS.forEach((l) => {
        const aro = malha(new TorusGeometry(0.15, 0.035, 8, 20), M.camisaEsc);
        aro.position.set(l * 0.4, 0.42, -0.07);
        aro.rotation.set(-Math.PI / 2 + 0.2, l * 0.6, -l * 0.62);
        g.add(aro);
      });
      g.position.set(0, 0.2, -0.03);
      g.scale.set(1, 0.97, 1.05);
      return g;
    };
    const naCabeca = casco();
    r.cabeca.add(naCabeca);
    const naMao = casco();
    // Pendurado ao lado do corpo, com a abertura virada para dentro.
    naMao.scale.setScalar(0.85);
    naMao.position.set(0.3, -0.05, 0.02);
    naMao.rotation.set(0.15, -Math.PI / 2, 0);
    r.bracos[1].mao.add(naMao);
    const orelhas = r.orelhas.map((o) => ({ o, p: o.position.clone(), rot: o.rotation.clone() }));
    r.capacete = (vestido) => {
      naCabeca.visible = vestido;
      naMao.visible = !vestido;
      orelhas.forEach(({ o, p, rot }) => {
        const l = Math.sign(p.x);
        if (vestido) {
          o.position.set(l * 0.44, 0.66, -0.1);
          o.rotation.set(-0.15, l * 0.55, -l * 0.62);
          o.scale.setScalar(0.5);
        } else {
          o.position.copy(p);
          o.rotation.copy(rot);
          o.scale.setScalar(1);
        }
      });
    };
    r.capacete(true);

    // Jaqueta por cima do corpo, com zíper e faixa refletiva.
    r.corpo.add(
      malha(
        torno([
          [0.49, 0.42],
          [0.565, 0.5],
          [0.57, 0.7],
          [0.47, 0.98],
          [0.34, 1.24],
          [0.24, 1.36],
        ]),
        M.jaqueta,
      ),
      malha(
        new TorusGeometry(0.25, 0.075, 10, 28).rotateX(Math.PI / 2),
        M.jaquetaEsc,
        0,
        1.33,
        0.02,
      ),
      malha(new TorusGeometry(0.53, 0.035, 8, 40).rotateX(Math.PI / 2), M.refletivo, 0, 0.78, 0),
      malha(new TorusGeometry(0.5, 0.025, 8, 40).rotateX(Math.PI / 2), M.refletivo, 0, 0.88, 0.01),
    );
    const ziper = malha(new BoxGeometry(0.03, 0.75, 0.03), M.prata, 0, 0.95, 0.5);
    ziper.rotation.x = -0.32;
    r.corpo.add(ziper);
    r.bracos.forEach(({ ombro, cotovelo, mao }) => {
      ombro.add(
        malha(bola(0.15), M.jaqueta, 0, -0.02, 0),
        malha(new CylinderGeometry(0.135, 0.125, 0.3, 16), M.jaqueta, 0, -0.16, 0),
      );
      cotovelo.add(
        malha(new CylinderGeometry(0.12, 0.115, 0.14, 16), M.jaqueta, 0, -0.05, 0),
        malha(new CylinderGeometry(0.117, 0.117, 0.04, 16), M.refletivo, 0, -0.1, 0),
      );
      mao.children[0].material = M.escuro;
    });

    // Bag térmica de entrega nas costas, com as alças passando pelos ombros.
    const bag = new Group();
    bag.add(
      malha(new BoxGeometry(0.9, 0.8, 0.46), M.bag),
      malha(new BoxGeometry(0.94, 0.08, 0.5), M.bagEsc, 0, 0.38, 0),
      malha(new BoxGeometry(0.5, 0.06, 0.02), M.refletivo, 0, 0.05, -0.24),
      malha(new BoxGeometry(0.5, 0.06, 0.02), M.refletivo, 0, -0.12, -0.24),
    );
    bag.position.set(0, 1.08, -0.66);
    r.corpo.add(bag);
    LADOS.forEach((l) =>
      r.corpo.add(
        malha(
          tubo([v(l * 0.2, 1.35, -0.42), v(l * 0.27, 1.4, 0.05), v(l * 0.3, 1.0, 0.45)], 0.04, 16),
          M.escuro,
        ),
      ),
    );
    // O rabo sai por baixo da bag.
    r.rabo.scale.set(1, 0.7, 0.9);
  },
};

/* Onda: no relógio comum a todos, o ratinho de índice n pula n * passo depois do primeiro.
   Em t = 1 (quadro parado, ver assentar) ninguém está no ar. */
const ONDA = { ciclo: 3.2, inicio: 1.3, pulo: 0.55, altura: 0.42, passo: 0.15 };
const onda = (t) => {
  const c = (((t - ONDA.inicio) % ONDA.ciclo) + ONDA.ciclo) % ONDA.ciclo;
  return c < ONDA.pulo ? Math.sin((Math.PI * c) / ONDA.pulo) * ONDA.altura : 0;
};

/* Braço: [ombro x, ombro z, cotovelo x]. Índice 0 = esquerda da tela, 1 = direita. */
const POSES = {
  solto: [
    [0.1, -0.22, -0.25],
    [0.1, 0.22, -0.25],
  ],
  acena: [
    [0.1, -0.22, -0.25],
    [-0.2, 2.35, -0.5],
  ],
  mexe: [
    [-0.95, 0.35, -0.75],
    [-0.95, -0.35, -0.75],
  ],
  escudo: [
    [-0.35, -0.55, -1.9],
    [-0.7, 0.1, -0.9],
  ],
  agronomia: [
    [-0.15, -1.42, 0],
    [-0.62, 0.1, -0.8],
  ],
  placa: [
    [-0.15, -1.42, 0],
    [0.1, 0.3, -0.4],
  ],
  livro: [
    [-0.6, -0.12, -0.75],
    [-0.6, 0.12, -0.75],
  ],
  lupa: [
    [0.1, -0.3, -0.4],
    [-1.35, 0.25, -0.75],
  ],
  prato: [
    [-0.62, -0.25, -0.7],
    [-0.62, 0.25, -0.7],
  ],
  festa: [
    [-0.2, -2.5, -0.2],
    [-0.2, 2.5, -0.2],
  ],
  rosca: [
    [0.05, -0.22, -0.3],
    [0.05, 0.22, -0.3],
  ],
  medita: [
    [-0.45, -0.75, -0.6],
    [-0.45, 0.75, -0.6],
  ],
  cofre: [
    [-0.62, -0.25, -0.7],
    [-1.35, 0.3, -0.9],
  ],
  pensa: [
    [-0.5, 0.35, -2.1],
    [0.1, 0.25, -0.3],
  ],
  // Ratoqueiro: mãos no guidão e braços cruzados na ficha.
  pilota: [
    [-1.3, 0.12, -0.3],
    [-1.3, -0.12, -0.3],
  ],
  cruza: [
    [-0.45, -0.62, -1.95],
    [-0.6, 0.62, -1.8],
  ],
};

class Ratinho {
  constructor({ aderecos = [], tracos = [], lenco = "barro", pose = "solto" }) {
    this.raiz = new Group();
    this.raiz.visible = false;
    this.pulo = new Group();
    const corpo = (this.corpo = new Group());
    this.raiz.add(corpo);
    corpo.add(malha(G.corpo, M.pelo));
    if (lenco) {
      const p = malha(G.ponta, M[lenco], 0.11, 1.08, 0.38);
      p.rotation.z = 0.35;
      corpo.add(malha(G.lenco, M[lenco], 0, 1.27, 0.02), malha(G.no, M[lenco], 0.06, 1.2, 0.33), p);
    }
    this.rabo = malha(G.rabo, M.pelo);
    corpo.add(this.rabo);

    this.pernas = [-1, 1].map((l) => {
      const g = new Group();
      g.position.set(l * 0.25, 0.4, 0);
      g.add(malha(G.perna, M.peloEsc), malha(G.pe, M.peloEsc, 0, -0.3, 0.12));
      this.raiz.add(g);
      return g;
    });
    this.bracos = [-1, 1].map((l) => {
      const ombro = new Group(),
        cotovelo = new Group(),
        mao = new Group();
      ombro.position.set(l * 0.35, 1.14, 0.05);
      cotovelo.position.y = -0.3;
      mao.position.y = -0.3;
      mao.add(malha(G.mao, M.peloEsc));
      cotovelo.add(malha(G.antebraco, M.pelo), mao);
      ombro.add(malha(G.braco, M.pelo), cotovelo);
      corpo.add(ombro);
      return { ombro, cotovelo, mao };
    });

    const c = (this.cabeca = new Group());
    c.position.set(0, 1.66, 0.06);
    c.add(
      malha(G.cabeca, M.pelo),
      malha(G.nariz, M.nariz, 0, 0.03, 0.88),
      ...G.boca.map((b) => malha(b, M.nariz)),
    );
    this.olhos = [];
    [-1, 1].forEach((l) => {
      const o = malha(G.orelha, M.pelo, l * 0.52, 0.3, -0.1);
      o.rotation.y = l * 0.3;
      (this.orelhas ??= []).push(o);
      o.add(malha(bola(0.23, 1, 1, 0.16), M.orelha, 0, 0, 0.012));
      const olho = new Group();
      olho.position.set(l * 0.185, 0.335, 0.36);
      olho.rotation.set(-0.25, l * 0.25, 0);
      olho.add(
        malha(G.olho, M.branco),
        malha(G.pupila, M.preto, -l * 0.015, -0.015, 0.083),
        malha(G.brilho, M.branco, 0.02, 0.025, 0.122),
      );
      this.olhos.push(olho);
      c.add(o, olho);
      [-0.22, 0, 0.22].forEach((a) => {
        const b = malha(G.bigode, M.bigode, l * 0.2, -0.02 + a * 0.2, 0.58);
        b.rotation.set(0, l > 0 ? 0.35 : Math.PI - 0.35, a * 1.1);
        b.castShadow = false;
        c.add(b);
      });
    });
    const t = (this.touca = new Group());
    t.position.set(0, 0.5, -0.1);
    t.rotation.x = -0.16;
    t.add(
      malha(G.faixa, M.touca),
      malha(G.fita, M.peloEsc, 0, -0.03, 0),
      malha(G.gomao, M.touca, 0, 0.42, 0),
    );
    for (let i = 0; i < 6; i++)
      t.add(malha(G.gomo, M.touca, Math.cos(i * 1.047) * 0.27, 0.31, Math.sin(i * 1.047) * 0.27));
    c.add(t);
    this.raiz.add(c);

    tracos.forEach((nome) => TRACOS[nome](this));

    this.poseBase = pose;
    this.anima = aderecos.map((a) => ADERECOS[a](this)).filter(Boolean);
    this.fase = Math.random() * 9;
    this.passada = 0;
    this.s = 1;
    this.x = -3;
    this.rumo = 0;
    this.andando = 0;
    this.espera = 0;
    this.dentro = false;
  }

  /** Recebe a marcação do slide; null = sair de cena pela borda mais próxima. */
  marcar(m, jaPronto) {
    if (!m) {
      if (this.dentro) {
        this.marca = null;
        this.alvo = this.x < LARG / 2 ? -3 : LARG + 3;
        this.vel = 9;
        if (jaPronto) this.x = this.alvo;
      }
      return;
    }
    const x = m.x / PX;
    if (!this.dentro) {
      const lado = m.entra ?? (x < LARG / 2 ? "esq" : "dir");
      this.x = lado === "esq" ? -2.5 : LARG + 2.5;
      if (lado === "baixo") {
        this.x = x;
        this.y = -ALT;
        this.rumo = 0;
      }
      this.atraso = m.atraso ?? 0;
      this.s = m.s ?? 1;
      this.dentro = true;
    }
    this.marca = m;
    // Fora da bancada não há chão para receber a sombra.
    this.raiz.traverse(
      (o) =>
        o.isMesh &&
        ((o.userData.sombra ??= o.castShadow), (o.castShadow = o.userData.sombra && !m.y)),
    );
    this.alvo = x;
    this.vel = Math.max(3.2, Math.abs(x - this.x) / 1.9);
    this.espera = 1 + Math.random() * 2;
    if (jaPronto) {
      this.x = x;
      this.s = m.s ?? 1;
      this.rumo = m.rumo ?? 0;
    }
  }

  quadro(t, dt) {
    this.raiz.visible = this.dentro;
    if (!this.dentro) return;
    const m = this.marca ?? {},
      d = this.alvo - this.x;
    const anda = Math.abs(d) > 0.02;
    if (anda) {
      const freia = this.marca ? Math.min(1, 0.25 + Math.abs(d) / 1.2) : 1;
      const passo = Math.sign(d) * Math.min(Math.abs(d), this.vel * freia * dt);
      this.x += passo;
      this.passada += Math.min(Math.abs(passo) * (2.6 / this.s), dt * 17);
    } else if (!this.marca) {
      this.dentro = false;
      return;
    } else if (m.passeio && (this.espera -= dt) <= 0) {
      const [a, b] = m.passeio;
      if (m.volta) {
        // Percurso contínuo: chega ao fim, sai por um lado e volta pelo outro.
        if (this.x > (a + b) / 2 / PX) this.x = a / PX;
        this.alvo = b / PX;
        this.espera = 0.01;
      } else {
        const meio = (a + b) / 2 / PX;
        this.alvo =
          (this.x < meio
            ? mistura(a, b, 0.7 + Math.random() * 0.3)
            : mistura(a, b, Math.random() * 0.3)) / PX;
        this.espera = 1.6 + Math.random() * 3;
      }
      this.vel = m.vel ?? 1.5;
    }
    const k = 1 - Math.exp(-dt * 9);
    this.andando = mistura(this.andando, anda ? 1 : 0, k);
    const querRumo = anda ? Math.sign(d) * 1.18 : (m.rumo ?? 0);
    this.rumo = mistura(this.rumo, querRumo, k);
    this.s = mistura(this.s, m.s ?? this.s, 1 - Math.exp(-dt * 3));

    const w = this.andando,
      f = this.passada,
      q = t + this.fase;
    let pulo = 0;
    if (!anda && m.onda != null) pulo = onda(t - m.onda * ONDA.passo);
    else if (!anda && m.pose === "festa") pulo = Math.abs(Math.sin(q * 4.5)) * 0.28;
    const sobe = Math.abs(Math.sin(f)) * 0.07 * w + pulo;
    const apoio = m.y ? ALT - m.y / PX - CHAO : 0;
    this.atraso -= dt;
    if (this.atraso <= 0 || !this.marca)
      this.y = mistura(this.y ?? 0, apoio, 1 - Math.exp(-dt * 5));
    this.raiz.position.set(this.x, CHAO + this.y + sobe * this.s, m.z ?? 0);
    this.raiz.rotation.set(0, this.rumo, Math.sin(f) * 0.035 * w);
    this.raiz.scale.setScalar(this.s);

    this.pernas[0].rotation.x = Math.sin(f) * 0.75 * w;
    this.pernas[1].rotation.x = -Math.sin(f) * 0.75 * w;
    const resp = 1 + Math.sin(q * 2.1) * 0.012;
    this.corpo.scale.set(2 - resp, resp, 2 - resp);
    this.rabo.rotation.set(Math.sin(q * 1.7) * 0.05, Math.sin(q * 1.9 + f) * 0.22, 0);
    this.cabeca.rotation.set(
      (m.pose === "livro" || this.poseBase === "livro" ? 0.2 : 0.03) +
        Math.sin(f * 2) * 0.04 * w +
        Math.sin(q * 1.1) * 0.025,
      Math.sin(q * 0.55) * 0.22 * (1 - w) + (m.olha ?? 0) * (1 - w),
      Math.sin(q * 0.8) * 0.045,
    );
    this.touca.rotation.z = Math.sin(q * 2.1 + f) * 0.03 + Math.sin(f) * 0.06 * w;
    const pisca = q % 3.7 < 0.13 ? 0.1 : 1;
    this.olhos.forEach((o) => (o.scale.y = pisca));

    const pose = !anda && m.pose ? m.pose : this.poseBase,
      livre = pose === "solto" ? 1 : 0;
    this.bracos.forEach((b, i) => {
      const [ox, oz, cx] = POSES[pose][i];
      const bal = (i ? 1 : -1) * Math.sin(f) * 0.6 * w * livre;
      b.ombro.rotation.x = mistura(b.ombro.rotation.x, ox + bal, k);
      b.ombro.rotation.z = mistura(b.ombro.rotation.z, oz, k);
      b.cotovelo.rotation.x = mistura(
        b.cotovelo.rotation.x,
        cx + (pose === "mexe" ? Math.sin(t * 2.6 + i) * 0.1 : 0),
        k,
      );
      b.cotovelo.rotation.z = pose === "acena" && i === 1 ? Math.sin(t * 8) * 0.4 : 0;
    });
    this.anima.forEach((a) => a(t, this));
  }
}

/* ---------- elenco ---------- */
const ELENCO = {
  chef: { aderecos: ["panela"], pose: "mexe", lenco: "barro" },
  guardiao: { aderecos: ["tampa"], pose: "escudo", lenco: "barro" },
  roteador: { aderecos: ["placa"], pose: "placa", lenco: "anil" },
  planejador: { aderecos: ["livro"], pose: "livro", lenco: "girassol" },
  avaliador: { aderecos: ["lupa"], pose: "lupa", lenco: "rosa" },
  feira: { aderecos: ["sacola"], lenco: "girassol" },
  garcom: { aderecos: ["prato"], pose: "prato", lenco: "barro" },
  livre: { lenco: "rosa" },
  // Slide do bem-estar: um ratinho para cada lado.
  fisico: { aderecos: ["halteres"], pose: "rosca", lenco: "barro" },
  cultural: { aderecos: ["cultural"], pose: "prato", lenco: "anil" },
  personalizacao: { aderecos: ["favorito"], pose: "cofre", lenco: "girassol" },
  mini: { lenco: "anil" },
  // Persona da história (slides 2 a 4): motoboy de Ratópolis.
  ratoqueiro: { tracos: ["motoboy"], lenco: null },
  // Despensa de mel: dois ursinhos-ratos de camisa vermelha.
  pooh: { tracos: ["pooh"], pose: "festa", lenco: null },
  poohMini: { tracos: ["pooh"], lenco: null },
  // Turma da abertura: uma pessoa do grupo em cada ratinho.
  loira: {
    tracos: ["loira", "oculosQuadrado", "regataGolaAlta"],
    aderecos: ["livro"],
    pose: "livro",
    lenco: null,
  },
  forte: { tracos: ["cacheado", "forte"], aderecos: ["agronomia"], pose: "agronomia", lenco: null },
  careca: {
    tracos: ["careca", "barba", "oculosQuadrado", "poloVinho"],
    pose: "prato",
    lenco: null,
  },
  ondulada: {
    tracos: ["ondulado", "oculosQuadrado", "blusaSocial"],
    aderecos: ["panela"],
    pose: "mexe",
    lenco: null,
  },
  bone: {
    tracos: ["bone", "oculosEsportivo", "camisaPreta"],
    aderecos: ["tampa"],
    pose: "escudo",
    lenco: null,
  },
  topete: {
    tracos: ["topete", "oculosEsportivo", "jaquetaBege"],
    aderecos: ["prato"],
    pose: "prato",
    lenco: null,
  },
};

export function iniciar(canvas, { aoAndar, aoMirar } = {}) {
  const r = new WebGLRenderer({
    canvas,
    alpha: true,
    antialias: true,
    powerPreference: "high-performance",
  });
  r.shadowMap.enabled = true;
  r.shadowMap.type = PCFShadowMap;
  materiais();
  geometrias();
  const cena = new Scene(),
    fov = 24;
  const dist = ALT / 2 / Math.tan((fov * Math.PI) / 360);
  const cam = new PerspectiveCamera(fov, LARG / ALT, 1, 60);
  cam.position.set(LARG / 2, ALT / 2, dist);
  cena.add(new HemisphereLight("#fff6e4", "#b98a5c", 2.1));
  const sol = new DirectionalLight("#ffe9c4", 2.7);
  sol.position.set(LARG / 2 - 4.5, 17, 10);
  sol.target.position.set(LARG / 2, 1, 0);
  sol.castShadow = true;
  sol.shadow.mapSize.set(2048, 1024);
  Object.assign(sol.shadow.camera, { left: -11, right: 11, top: 7, bottom: -5, near: 1, far: 34 });
  sol.shadow.radius = 5;
  sol.shadow.normalBias = 0.03;
  const contra = new DirectionalLight("#dfe8ff", 0.9);
  contra.position.set(LARG, 6, -8);
  contra.target = sol.target;
  const chao = new Mesh(
    new PlaneGeometry(30, 10).rotateX(-Math.PI / 2),
    new ShadowMaterial({ color: "#3a2410", opacity: 0.24 }),
  );
  chao.position.set(LARG / 2, CHAO, 0);
  chao.receiveShadow = true;
  cena.add(sol, sol.target, contra, chao);

  const ratos = {};
  const rato = (id) => {
    if (!ratos[id]) cena.add((ratos[id] = new Ratinho(ELENCO[id])).raiz);
    return ratos[id];
  };
  Object.keys(ELENCO).forEach(rato);
  const caldeirao = criarCaldeirao({ cena, cam, ratos, M, malha, torno });
  const cozinha = criarCozinha({ cena, cam, ratos, M, malha, torno, chao });
  const dossie = criarDossie({ cena, cam, ratos, M, malha, torno, bola, tubo, chao });

  let parado = false,
    ultimo = 0,
    relogio = 0,
    pedido = 0;
  const desenhar = (dt) => {
    relogio += dt;
    for (const id in ratos) ratos[id].quadro(relogio, dt);
    caldeirao.atualizar(dt);
    cozinha.atualizar(dt);
    dossie.atualizar(dt);
    r.render(cena, cam);
    aoAndar?.((id) => (ratos[id].dentro ? ratos[id].x * PX : null));
    aoMirar?.(dossie.mira());
  };
  const laco = (agora) => {
    pedido = requestAnimationFrame(laco);
    const dt = Math.min(0.05, (agora - ultimo) / 1000);
    ultimo = agora;
    if (!document.hidden) desenhar(dt);
  };
  // Parado, resolve a pose final e desenha um único quadro.
  const assentar = () => {
    for (let i = 0; i < 40; i++) for (const id in ratos) ratos[id].quadro(1, 0.05);
    desenhar(0);
  };
  const api = {
    /** Liga o sopão: "mergulho" toca a transição, "pronto" mostra o fim dela, null desliga. */
    sopa(modo) {
      if (!modo) caldeirao.sair();
      else if (parado && caldeirao.ativo) caldeirao.concluir();
      else if (!caldeirao.ativo) caldeirao.entrar(parado || modo === "pronto");
    },
    /** Liga a cozinha da arquitetura; `imediato` pula o voo da câmera. */
    cozinha(ligar, imediato) {
      if (!ligar) return cozinha.sair();
      if (!cozinha.ativo) cozinha.entrar(imediato || parado);
      if (parado) desenhar(0);
    },
    ancoras: () => cozinha.ancoras(),
    /** Liga a história do Ratoqueiro: "manchete", "ficha", "missao" ou null para desligar. */
    dossie(nome, imediato) {
      if (!nome) return dossie.sair();
      dossie.entrar(nome, imediato || parado);
      if (parado) desenhar(0);
    },
    cena(marcas, imediato = false) {
      const ids = new Set(marcas.map((m) => m.id));
      for (const id in ratos) if (!ids.has(id)) ratos[id].marcar(null, imediato || parado);
      marcas.forEach((m) =>
        rato(m.id).marcar(parado ? { ...m, passeio: null } : m, imediato || parado),
      );
      if (parado) {
        cozinha.concluir();
        dossie.concluir();
        assentar();
      }
    },
    tamanho(escala) {
      r.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
      r.setSize(Math.round(LARG * PX * escala), Math.round(ALT * PX * escala), false);
      if (parado) desenhar(0);
    },
    pausar(p) {
      parado = p;
      cancelAnimationFrame(pedido);
      if (!p) {
        ultimo = performance.now();
        pedido = requestAnimationFrame(laco);
      }
    },
    info: () => ({ ...r.info.render }),
  };
  return api;
}
