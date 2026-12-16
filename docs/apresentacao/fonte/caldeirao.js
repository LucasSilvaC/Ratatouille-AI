// Caldeirão do sopão (slide do problema): a câmera avança, empurra a turma para dentro do sopão e olha de cima.
// Empacotado junto com ratinhos.js.
import {
  BoxGeometry,
  CanvasTexture,
  CircleGeometry,
  CylinderGeometry,
  Group,
  Mesh,
  MeshBasicMaterial,
  MeshStandardMaterial,
  SphereGeometry,
  SRGBColorSpace,
  TorusGeometry,
  Vector3,
} from "three";

const RAIO = 5.6,
  BOCA = 5.3, // altura da borda, a partir do fundo
  SOPA = 4.5;
const CENTRO = new Vector3(9.6, -0.5, -11);
const NIVEL = CENTRO.y + SOPA;

// Segundos do mergulho: o caldeirão cai, a câmera empurra, a turma pula e a câmera sobe.
const CAI = 0.5,
  EMPURRA = [0.55, 1.5],
  PULO = 1.3,
  VOO = 0.85,
  SOBE = [1.35, 3.1];
export const DURACAO = 3.6;

// Câmera final, quase a pino, e onde cada ratinho boia (x, z a partir do centro do caldeirão).
const OLHO = new Vector3(CENTRO.x, NIVEL + 12.4, CENTRO.z + 6.6),
  MIRA = new Vector3(CENTRO.x, NIVEL, CENTRO.z + 0.1);
const BOIA = {
  topete: [-3.6, 3.15],
  ondulada: [-2.2, 3.3],
  loira: [-0.75, 3.4],
  forte: [0.75, 3.4],
  bone: [2.2, 3.3],
  careca: [3.6, 3.15],
  // O Ratoqueiro, da história dos slides anteriores, cai junto com a turma.
  ratoqueiro: [-4.05, 1.35],
};
const TAM = 0.54;

const limita = (x) => Math.max(0, Math.min(1, x));
const suave = (x) => ((x = limita(x)), x * x * x * (x * (x * 6 - 15) + 10));
const trecho = (t, [a, b]) => suave((t - a) / (b - a));
const mistura = (a, b, t) => a + (b - a) * t;

function texturaSopa() {
  const n = 1024,
    c = document.createElement("canvas");
  c.width = c.height = n;
  const g = c.getContext("2d");
  const fundo = g.createRadialGradient(n / 2, n / 2, 0, n / 2, n / 2, n / 2);
  fundo.addColorStop(0, "#8f2c12");
  fundo.addColorStop(0.75, "#8a2a11");
  fundo.addColorStop(1, "#6d1f0c");
  g.fillStyle = fundo;
  g.fillRect(0, 0, n, n);
  // Redemoinho do caldo, discreto para não brigar com o texto.
  g.lineCap = "round";
  for (let i = 0; i < 90; i++) {
    const r = 40 + Math.random() * 470,
      a = Math.random() * 7;
    g.strokeStyle = i % 2 ? "rgba(206,88,36,.16)" : "rgba(70,16,4,.16)";
    g.lineWidth = 4 + Math.random() * 20;
    g.beginPath();
    g.arc(n / 2, n / 2, r, a, a + 0.4 + Math.random() * 1.1);
    g.stroke();
  }
  // Gotas de azeite.
  for (let i = 0; i < 150; i++) {
    const r = 400 + Math.random() * 110,
      a = Math.random() * 7;
    g.fillStyle = "rgba(242,160,60,.3)";
    g.beginPath();
    g.arc(n / 2 + Math.cos(a) * r, n / 2 + Math.sin(a) * r, 2 + Math.random() * 7, 0, 7);
    g.fill();
  }
  const t = new CanvasTexture(c);
  t.colorSpace = SRGBColorSpace;
  t.anisotropy = 4;
  return t;
}

function texturaSombra() {
  const c = document.createElement("canvas");
  c.width = c.height = 128;
  const g = c.getContext("2d");
  const d = g.createRadialGradient(64, 64, 20, 64, 64, 64);
  d.addColorStop(0, "rgba(40,16,4,.6)");
  d.addColorStop(1, "rgba(40,16,4,0)");
  g.fillStyle = d;
  g.fillRect(0, 0, 128, 128);
  return new CanvasTexture(c);
}

/** `malha` e `torno` vêm de ratinhos.js; `M` são os materiais de massinha. */
export function criarCaldeirao({ cena, cam, ratos, M, malha, torno }) {
  const raiz = new Group();
  raiz.visible = false;
  cena.add(raiz);

  const parede = torno(
    [
      [0, 0],
      [3.9, 0],
      [5.2, 0.7],
      [6, 2.3],
      [5.95, 3.9],
      [5.7, 4.9],
      [5.75, BOCA],
    ],
    72,
  );
  const dentro = new CylinderGeometry(RAIO + 0.05, RAIO + 0.05, 2, 72, 1, true);
  const barroDentro = new MeshStandardMaterial({ color: "#7c3018", roughness: 0.9, side: 1 });
  raiz.add(
    malha(parede, M.barro),
    malha(dentro, barroDentro, 0, BOCA - 1, 0),
    malha(new TorusGeometry(RAIO + 0.12, 0.3, 18, 80).rotateX(Math.PI / 2), M.barroEsc, 0, BOCA, 0),
    malha(new TorusGeometry(5.9, 0.13, 12, 80).rotateX(Math.PI / 2), M.touca, 0, 4, 0),
    malha(new TorusGeometry(6.02, 0.13, 12, 80).rotateX(Math.PI / 2), M.touca, 0, 3.4, 0),
  );
  for (const l of [-1, 1]) {
    const alca = malha(new TorusGeometry(0.85, 0.26, 14, 32), M.barroEsc, l * 6.1, 3.9, 0);
    raiz.add(alca);
  }
  const sombra = new Mesh(
    new CircleGeometry(8, 40).rotateX(-Math.PI / 2),
    new MeshBasicMaterial({ map: texturaSombra(), transparent: true, depthWrite: false }),
  );
  sombra.visible = false;
  cena.add(sombra);

  /* Caldo com ondas calculadas nos vértices. */
  const caldo = new Mesh(
    new CircleGeometry(RAIO, 72).rotateX(-Math.PI / 2),
    new MeshStandardMaterial({ map: texturaSopa(), roughness: 0.42 }),
  );
  caldo.position.y = SOPA;
  caldo.receiveShadow = true;
  raiz.add(caldo);

  /* Legumes boiando perto da borda, longe do texto. */
  const flutua = [];
  const por = (o, ang, r, gira = 1) => {
    raiz.add(o);
    flutua.push({ o, ang, r, gira, fase: ang * 5 });
  };
  const rodela = () => {
    const g = new Group();
    g.add(
      malha(new CylinderGeometry(0.34, 0.34, 0.16, 24), M.cenoura),
      malha(new CylinderGeometry(0.15, 0.15, 0.18, 16), M.girassol),
    );
    return g;
  };
  const folha = () => {
    const g = new Group();
    g.add(
      malha(new SphereGeometry(0.34, 18, 10).scale(1, 0.14, 0.5), M.folha),
      malha(new SphereGeometry(0.24, 18, 10).scale(1, 0.14, 0.5), M.folha, 0.2, 0.02, 0.2),
    );
    return g;
  };
  const tomate = () => {
    const g = new Group();
    g.add(
      malha(new SphereGeometry(0.36, 22, 14).scale(1, 0.8, 1), M.tomate),
      malha(new SphereGeometry(0.13, 10, 6).scale(1, 0.35, 1), M.folha, 0, 0.28, 0),
    );
    return g;
  };
  const batata = () => malha(new SphereGeometry(0.3, 14, 10).scale(1.1, 0.7, 0.9), M.loiro);
  [
    [batata, 214, 5.1],
    [rodela, 200, 5.15],
    [folha, 187, 5.2],
    [tomate, 173, 5.2],
    [folha, 128, 5.1],
    [tomate, 52, 5.1],
    [batata, 7, 5.2],
    [rodela, -7, 5.2],
    [folha, -20, 5.15],
    [tomate, -34, 5.1],
    [rodela, 100, 5],
    [batata, 82, 5.05],
  ].forEach(([f, graus, r], i) => por(f(), (graus * Math.PI) / 180, r, i % 2 ? 1 : -1));

  /* Bolhas da fervura, pelas bordas. */
  const matBolha = new MeshStandardMaterial({ color: "#c65a2b", roughness: 0.25 });
  const bolhas = Array.from({ length: 16 }, (_, i) => {
    const o = new Mesh(new SphereGeometry(0.17, 16, 10), matBolha);
    raiz.add(o);
    return { o, fase: i * 0.41, ciclo: -1 };
  });

  /* Respingos: cada ratinho usa um punhado de gotas e um anel de onda. */
  const matGota = new MeshStandardMaterial({ color: "#b8431d", roughness: 0.3 });
  const gotaGeo = new SphereGeometry(0.13, 10, 8);
  const ids = Object.keys(BOIA);
  const respingos = ids.map(() => {
    const anel = new Mesh(
      new TorusGeometry(1, 0.05, 8, 40).rotateX(Math.PI / 2),
      new MeshBasicMaterial({ color: "#e08a55", transparent: true, depthWrite: false }),
    );
    raiz.add(anel);
    const gotas = Array.from({ length: 13 }, (_, i) => {
      const o = new Mesh(gotaGeo, matGota);
      raiz.add(o);
      const a = i * 2.4;
      const f = 1 + ((i * 7) % 5) * 0.4;
      return { o, vx: Math.cos(a) * f, vz: Math.sin(a) * f, vy: 4 + ((i * 3) % 4) * 1.1 };
    });
    return { anel, gotas };
  });

  const camInicio = cam.position.clone();
  const camPerto = new Vector3(camInicio.x, camInicio.y + 0.6, camInicio.z - 7);
  const olhar = new Vector3();
  let ativo = false,
    t = 0,
    saida = {};

  const ondas = (x, z) =>
    Math.sin(x * 1.3 + t * 1.5) * 0.035 + Math.sin(z * 1.7 - t * 1.2 + x * 0.4) * 0.035;

  function atualizar(dt) {
    if (!ativo) return;
    t += dt;

    // O caldeirão despenca atrás da turma, achata e volta.
    const queda = limita(t / CAI);
    const d = t - CAI;
    const amassa = d > 0 ? Math.exp(-d * 7) * Math.cos(d * 20) * 0.13 : 0;
    raiz.position.set(CENTRO.x, CENTRO.y + (1 - queda * queda) * 17, CENTRO.z);
    raiz.scale.set(1 + amassa * 0.6, 1 - amassa, 1 + amassa * 0.6);
    sombra.position.set(CENTRO.x, CENTRO.y + 0.02, CENTRO.z);
    sombra.material.opacity = queda * queda;

    // Câmera: avança empurrando e depois sobe para olhar dentro da panela.
    const avanca = trecho(t, EMPURRA);
    const sobe = trecho(t, SOBE);
    cam.position.lerpVectors(camInicio, camPerto, avanca).lerp(OLHO, sobe);
    cam.position.y += Math.sin(sobe * Math.PI) * 4;
    const treme = d > 0 ? Math.exp(-d * 9) * Math.sin(d * 55) * 0.12 : 0;
    olhar.set(CENTRO.x, camInicio.y, 0).lerp(MIRA, sobe);
    olhar.y += treme;
    cam.lookAt(olhar);

    ids.forEach((id, i) => {
      const rato = ratos[id].raiz;
      const [bx, bz] = BOIA[id];
      const de = saida[id];
      const ini = PULO + Math.abs(i - 2.5) * 0.07;
      const voo = limita((t - ini) / VOO);
      const fx = CENTRO.x + bx,
        fz = CENTRO.z + bz;
      const onda = ondas(bx, bz);
      const naSopa = t - ini - VOO;
      if (naSopa >= 0) {
        // Afunda no mergulho, volta à tona e fica boiando.
        const tona = 1 - Math.exp(-naSopa * 3.2) * Math.cos(naSopa * 6);
        rato.position.set(fx, NIVEL - 2.6 * TAM + tona * 1.65 * TAM + onda * 2, fz);
        rato.rotation.set(
          -0.72 * limita(naSopa * 2.5),
          -bx * 0.06,
          Math.sin(t * 1.3 + i * 2) * 0.07,
        );
        rato.scale.setScalar(TAM);
      } else {
        // Susto quando a panela cai; depois a tela empurra e a turma voa para dentro.
        const pulinho = d > 0 && d < 0.35 ? Math.sin((d / 0.35) * Math.PI) * 0.5 : 0;
        // Primeiro sobe, depois avança: assim ninguém atravessa a parede da panela.
        const z0 = Math.max(de.z - avanca * 1.6 * (1 - voo), -3.9);
        // Balística: horizontal quase constante e parábola vertical (gravidade fixa),
        // para subir rápido, desacelerar no topo e despencar acelerando na sopa.
        const vai = limita((voo - 0.08) / 0.92);
        rato.position.set(
          mistura(de.x, fx, vai),
          mistura(de.y, NIVEL - 2.6 * TAM, voo) + pulinho + 4 * 5.5 * voo * (1 - voo),
          mistura(z0, fz, vai),
        );
        rato.rotation.set(
          -avanca * 0.28 - voo * Math.PI * 2,
          de.rumo,
          Math.sin(t * 22 + i) * 0.06 * avanca,
        );
        rato.scale.setScalar(mistura(de.s, TAM, voo));
      }

      const { anel, gotas } = respingos[i];
      const q = naSopa;
      anel.visible = q > 0 && q < 1.3;
      if (anel.visible) {
        anel.position.set(bx, SOPA + 0.05, bz);
        anel.scale.setScalar(0.4 + q * 1.5);
        anel.material.opacity = 0.8 * (1 - q / 1.3);
      }
      gotas.forEach(({ o, vx, vy, vz }) => {
        const y = vy * q - 6 * q * q;
        o.visible = q > 0 && y > -0.1;
        if (o.visible) o.position.set(bx + vx * q, SOPA + y, bz + vz * q);
      });
    });

    const p = caldo.geometry.attributes.position;
    for (let i = 0; i < p.count; i++) p.setY(i, ondas(p.getX(i), p.getZ(i)));
    p.needsUpdate = true;
    flutua.forEach(({ o, ang, r, gira, fase }) => {
      const a = ang + Math.sin(t * 0.25 + fase) * 0.05;
      const x = Math.cos(a) * r,
        z = -Math.sin(a) * r;
      o.position.set(x, SOPA + 0.06 + ondas(x, z), z);
      o.rotation.set(
        Math.sin(t * 1.1 + fase) * 0.16,
        fase + t * 0.12 * gira,
        Math.cos(t + fase) * 0.14,
      );
    });
    bolhas.forEach((b, i) => {
      const u = t * 0.55 + b.fase;
      const ciclo = Math.floor(u),
        f = u - ciclo;
      const a = (i * 2.399 + ciclo * 1.7) % (Math.PI * 2);
      const r = 4.95 + ((i * 5 + ciclo * 3) % 5) * 0.1;
      b.o.position.set(Math.cos(a) * r, SOPA, Math.sin(a) * r);
      b.o.scale.setScalar(f < 0.85 ? 0.3 + f : Math.max(0.01, (1 - f) * 7));
    });
  }

  return {
    atualizar,
    get ativo() {
      return ativo;
    },
    /** `pronto` pula o mergulho e já mostra a turma na sopa. */
    entrar(pronto) {
      ativo = true;
      t = pronto ? DURACAO + 3 : 0;
      ids.forEach((id) => {
        const { position, rotation, scale } = ratos[id].raiz;
        saida[id] = { x: position.x, y: position.y, z: position.z, rumo: rotation.y, s: scale.x };
      });
      raiz.visible = sombra.visible = true;
      atualizar(0);
    },
    concluir() {
      if (ativo) t = Math.max(t, DURACAO + 3);
    },
    sair() {
      if (!ativo) return;
      ativo = raiz.visible = sombra.visible = false;
      cam.position.copy(camInicio);
      cam.rotation.set(0, 0, 0);
      // A turma some com a sopa, em vez de atravessar o slide seguinte andando.
      ids.forEach((id) => {
        ratos[id].dentro = ratos[id].raiz.visible = false;
        ratos[id].marca = null;
      });
    },
  };
}
