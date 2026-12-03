// SVG geometry and palette ported from design/proposta-loading.html.
// Only trusted, local artwork is interpolated; never pass user content here.
interface IHeadOptions {
  cores?: Partial<typeof COR> & { toucaBorda?: string };
  semBigode?: boolean;
  boca?: "feliz" | "aberta" | "concentrado" | "oh";
  olho?: "fechado" | "grande";
  sobrancelha?: boolean;
}
export interface IMouseActivity {
  nome?: string;
  msg?: string;
  fr?: number;
  tr?: number;
  atras?: string;
  meio?: string;
  frente?: string;
  modo?: string;
  rosto?: IHeadOptions;
}
const COR = {
  pelo: "#4E8A5E",
  sombra: "#2D6A4F",
  orelhaTras: "#3F7A50",
  barriga: "#D9E9C9",
  orelha: "#F2B7A6",
  orelhaTrasIn: "#E39C8A",
  focinho: "#2A1F1A",
  touca: "#FFF8EA",
  rosa: "#E2577B",
};

/* ---------- cabeça (também é o símbolo da logo) ---------- */
function cabeca(o: IHeadOptions = {}) {
  const c = Object.assign({}, COR, o.cores || {});
  const bigode = o.semBigode
    ? ""
    : `<path d="M91 72.5l11-1.5M91 75.5l10 3" stroke="${c.sombra}" stroke-width="1.3" stroke-linecap="round"/>`;
  const boca = {
    feliz: `<path d="M81 75.5q4 3.2 8-.6" stroke="${c.focinho}" stroke-width="1.7" fill="none" stroke-linecap="round"/>`,
    aberta: `<path d="M81.5 74.5q3.5 6 7.5-.5z" fill="${c.focinho}"/>`,
    concentrado: `<path d="M82 76h6" stroke="${c.focinho}" stroke-width="1.7" stroke-linecap="round"/>`,
    oh: `<ellipse cx="85" cy="76.5" rx="2" ry="2.6" fill="${c.focinho}"/>`,
  }[o.boca || "feliz"];
  const olho =
    o.olho === "fechado"
      ? `<path d="M74 57.5q3 2.6 6 0" stroke="${c.focinho}" stroke-width="1.8" fill="none" stroke-linecap="round"/>`
      : o.olho === "grande"
        ? `<ellipse cx="77" cy="56.5" rx="3.8" ry="4.6" fill="${c.focinho}"/><circle cx="78.4" cy="55" r="1.4" fill="#fff"/>`
        : `<ellipse cx="77" cy="57" rx="3.1" ry="3.7" fill="${c.focinho}"/><circle cx="78.1" cy="55.8" r="1.1" fill="#fff"/>`;
  const sobr = o.sobrancelha
    ? `<path d="M72.5 49.5l7 1.5" stroke="${c.sombra}" stroke-width="1.8" stroke-linecap="round"/>`
    : "";
  return `
  <circle cx="85" cy="45" r="9" fill="${c.orelhaTras}"/><circle cx="85.5" cy="45.5" r="5" fill="${c.orelhaTrasIn}"/>
  <circle cx="44" cy="53" r="14" fill="${c.pelo}"/><circle cx="45" cy="54" r="8.5" fill="${c.orelha}"/>
  <circle cx="64" cy="63" r="20" fill="${c.pelo}"/>
  <ellipse cx="82" cy="68" rx="14.5" ry="10" transform="rotate(-10 82 68)" fill="${c.pelo}"/>
  <ellipse cx="86" cy="71.5" rx="8.5" ry="5" fill="${c.barriga}" opacity=".55"/>
  <circle cx="96.5" cy="65" r="4.4" fill="${c.focinho}"/>
  <g class="r-olho">${olho}</g>${sobr}
  <circle cx="72" cy="70" r="3.6" fill="${c.rosa}" opacity=".28"/>
  ${boca}${bigode}
  <g class="r-touca">
    <g fill="${c.toucaBorda || "#D9C9A6"}"><circle cx="55" cy="33" r="10"/><circle cx="64" cy="27" r="12"/><circle cx="73" cy="33" r="10"/><path d="M48.5 36.5h31v9.5q-15.5 4.5-31 0z"/></g>
    <circle cx="55" cy="33" r="8.5" fill="${c.touca}"/><circle cx="64" cy="27" r="10.5" fill="${c.touca}"/><circle cx="73" cy="33" r="8.5" fill="${c.touca}"/>
    <path d="M50 38h28v7q-14 4-28 0z" fill="${c.touca}"/>
    <path d="M50 41.5h28" stroke="${c.sombra}" stroke-width="2.4"/>
  </g>`;
}

/* ---------- ratinho de corpo inteiro ---------- */
export function mouseArtwork(a: IMouseActivity, stationary = false) {
  const { fr = 0, tr = 0, atras = "", meio = "", frente = "", modo = "anda", rosto = {} } = a;
  const classe = stationary
    ? `parado ${modo.includes("le") ? "le" : ""} ${modo.includes("desliza") ? "desliza" : ""}`
    : modo;
  return `<svg class="rato ${classe}" viewBox="-24 -52 164 202" aria-hidden="true" focusable="false"><g class="r-todo">
  ${atras}
  <g class="r-cauda"><path d="M40 114C22 120 10 106 18 95c6-8 17-3 13 5" fill="none" stroke="${COR.sombra}" stroke-width="4.5" stroke-linecap="round"/></g>
  <g class="r-pt"><path d="M52 114v11" stroke="${COR.sombra}" stroke-width="9" stroke-linecap="round"/><ellipse cx="56" cy="129" rx="8" ry="4.5" fill="${COR.sombra}"/></g>
  <g class="r-bt"><g transform="rotate(${tr} 62 86)"><path d="M62 86l10 16" stroke="${COR.sombra}" stroke-width="7" stroke-linecap="round"/><circle cx="72" cy="103" r="4.6" fill="${COR.sombra}"/></g></g>
  <ellipse cx="58" cy="100" rx="21" ry="24" fill="${COR.pelo}"/>
  <ellipse cx="64.5" cy="104" rx="11.5" ry="16" fill="${COR.barriga}"/>
  <g class="r-pf"><path d="M63 118v7" stroke="${COR.pelo}" stroke-width="9.5" stroke-linecap="round"/><ellipse cx="67.5" cy="129" rx="8.5" ry="4.6" fill="${COR.pelo}"/></g>
  ${meio}
  <g class="r-cabeca">${cabeca(rosto)}</g>
  <g class="r-bf"><g transform="rotate(${fr} 66 88)"><path d="M66 88l12 14" stroke="${COR.pelo}" stroke-width="7.5" stroke-linecap="round"/><circle cx="79" cy="103" r="5" fill="${COR.pelo}"/></g></g>
  ${frente}
  </g></svg>`;
}

/* ---------- adereços ---------- */
const nota = (x: number, y: number, d: number) =>
  `<g class="nota" style="animation-delay:${d}s"><g transform="translate(${x} ${y})"><path d="M0 0V-10l7-2V-2" fill="none" stroke="${COR.sombra}" stroke-width="1.6"/><circle cx="-1.6" cy="0" r="2.4" fill="${COR.sombra}"/><circle cx="5.4" cy="-2" r="2.4" fill="${COR.sombra}"/></g></g>`;
const gotaChuva = (x: number, y: number, d: number) =>
  `<path class="gota-chuva" style="animation-delay:${d}s" d="M${x} ${y}l-2 7" stroke="#7C93C9" stroke-width="2" stroke-linecap="round"/>`;

export const mouseActivities = {
  feira: {
    nome: "Na feira",
    msg: "Indo à feira buscar ingredientes",
    fr: 0,
    tr: 10,
    meio: `<g class="p-sacola"><path d="M71 112C71 97 88 97 88 112" fill="none" stroke="#B5844E" stroke-width="2.6"/>
      <path d="M85 111l6-19" stroke="#5E9B4A" stroke-width="4" stroke-linecap="round"/><path d="M91 92l2-7M91 92l5-4" stroke="#5E9B4A" stroke-width="2.4" stroke-linecap="round"/>
      <circle cx="76" cy="109" r="5.5" fill="#D2352C"/><path d="M76 103.5l-1.5-2.5M76 103.5l2.5-1.5" stroke="#2D6A4F" stroke-width="1.6" stroke-linecap="round"/>
      <path d="M67 110h24l-2.5 19h-19z" fill="#E8C79A"/><path d="M67 110h24l-.4 3H67.4z" fill="#D7B27E"/></g>`,
  },
  balao: {
    nome: "De balão",
    msg: "Enchendo a semana de ideias",
    fr: -95,
    tr: 0,
    rosto: { olho: "grande" },
    atras: `<g class="p-balao"><path d="M80 74C92 50 98 30 103 10" fill="none" stroke="#5A5045" stroke-width="1.4"/>
      <path d="M103 9l-3 4.5h6z" fill="#B83A5C"/><ellipse cx="103" cy="-7" rx="13" ry="16" fill="#E2577B"/><ellipse cx="98" cy="-13" rx="3" ry="5.5" fill="#fff" opacity=".45"/></g>`,
  },
  chuva: {
    nome: "Na chuva",
    msg: "Chova ou faça sol, já está saindo",
    fr: -60,
    tr: 0,
    atras: `<g>${gotaChuva(4, -4, 0)}${gotaChuva(20, 20, -0.3)}${gotaChuva(-6, 40, -0.6)}${gotaChuva(126, 6, -0.15)}${gotaChuva(134, 34, -0.45)}${gotaChuva(122, 60, -0.75)}${gotaChuva(10, 70, -0.5)}</g>
      <path d="M85 84L78 -2" stroke="#2A1F1A" stroke-width="2.4" stroke-linecap="round"/>
      <path d="M36 -2Q78 -46 120 -2q-7-6-14 0q-7-6-14 0q-7-6-14 0q-7-6-14 0q-7-6-14 0q-7-6-14 0z" fill="#B9472B"/>
      <path d="M78 -24Q66 -14 64 -2q7-6 14 0z" fill="#F2B630"/><path d="M78 -24Q90 -14 92 -2q-7-6-14 0z" fill="#9E3921"/>
      <circle cx="78" cy="-26" r="2.6" fill="#2A1F1A"/>`,
  },
  livro: {
    nome: "Lendo receitas",
    msg: "Folheando o caderno de receitas",
    fr: -40,
    tr: -40,
    modo: "anda le",
    rosto: { boca: "concentrado" },
    meio: `<path d="M72 86L86 78L100 81L100 94L86 91L72 99Z" fill="#B9472B"/>
      <path d="M74 86L86 80L86 90L74 96Z" fill="#FFFCF6"/><path d="M86 80L98 82.5L98 92.5L86 90Z" fill="#F5ECD9"/>
      <path d="M76.5 87.5l7-3.5M76.5 91l7-3.5M88.5 84l7 1.4M88.5 87.5l7 1.4" stroke="#C9B994" stroke-width="1.2" stroke-linecap="round"/>`,
  },
  pandeiro: {
    nome: "No pandeiro",
    msg: "Batucando os últimos detalhes",
    fr: -40,
    tr: -55,
    rosto: { olho: "fechado", boca: "aberta" },
    meio: `<g class="p-pandeiro"><ellipse cx="97" cy="84" rx="10.5" ry="12.5" fill="#C58A4A"/><ellipse cx="97" cy="84" rx="8" ry="10" fill="#FFF3DC"/>
      <rect x="95.5" y="70.5" width="3" height="4" rx="1" fill="#F2B630"/><rect x="106" y="82" width="3" height="4" rx="1" fill="#F2B630"/><rect x="95.5" y="94" width="3" height="4" rx="1" fill="#F2B630"/></g>`,
    frente: `${nota(108, 64, 0)}${nota(114, 80, -0.9)}`,
  },
  pipa: {
    nome: "Soltando pipa",
    msg: "Esperando o vento certo",
    fr: -60,
    tr: 0,
    rosto: { olho: "grande" },
    atras: `<g class="p-fio"><path d="M85 84C64 52 30 10 2 -24" fill="none" stroke="#5A5045" stroke-width="1.2"/>
      <g class="p-pipa"><path d="M2 -46L16 -26L2 -6L-12 -26Z" fill="#F2B630"/><path d="M2 -46L16 -26H2ZM2 -26H-12L2 -6Z" fill="#B9472B"/>
      <path d="M2 -6c-4 6 4 10 0 16s4 10 0 16" fill="none" stroke="#5A5045" stroke-width="1.2"/>
      <path d="M-2 4l4 2.5-4 2.5zM6 4L2 6.5 6 9z" fill="#E2577B"/><path d="M-2 18l4 2.5-4 2.5zM6 18L2 20.5 6 23z" fill="#1E3A8A"/></g></g>`,
  },
  horta: {
    nome: "Na horta",
    msg: "Regando o que vai para o prato",
    fr: -40,
    tr: 0,
    meio: `<g transform="rotate(10 86 91)"><path d="M100 92l16-9" stroke="#1E3A8A" stroke-width="3.4" stroke-linecap="round"/>
      <ellipse cx="117" cy="82" rx="2.6" ry="4.2" transform="rotate(-30 117 82)" fill="#1E3A8A"/>
      <path d="M84 86h18v14a3 3 0 0 1-3 3H87a3 3 0 0 1-3-3z" fill="#2F55B8"/><path d="M84 92h18" stroke="#F2B630" stroke-width="2"/>
      <path d="M88 86c0-8 10-8 10 0" fill="none" stroke="#1E3A8A" stroke-width="2.6"/></g>
      <g fill="#7C93C9"><circle class="gota" cx="117" cy="90" r="1.7"/><circle class="gota" style="animation-delay:-.3s" cx="121" cy="89" r="1.5"/><circle class="gota" style="animation-delay:-.6s" cx="114" cy="91" r="1.5"/></g>
      <path d="M120 132v-8" stroke="#5E9B4A" stroke-width="2" stroke-linecap="round"/><path d="M120 126c-5-1-6-5-5-7 3 0 5 3 5 7zM120 125c4-1 6-4 5-7-3 0-5 3-5 7z" fill="#5E9B4A"/>`,
  },
  malabares: {
    nome: "Malabares",
    msg: "Equilibrando as escolhas da semana",
    fr: -70,
    tr: -60,
    rosto: { olho: "grande", boca: "oh" },
    frente: `<g transform="translate(100 30) scale(1 1.5)"><g class="p-gira">
      <circle cx="0" cy="-15" r="4.8" fill="#F2B630"/><circle cx="13" cy="7.5" r="4.8" fill="#5E9B4A"/><circle cx="-13" cy="7.5" r="4.8" fill="#D2352C"/></g></g>`,
  },
  skate: {
    nome: "De skate",
    msg: "Deslizando entre as receitas",
    fr: -75,
    tr: 0,
    modo: "desliza",
    rosto: { boca: "aberta" },
    atras: `<g class="p-vel"><path d="M6 98h14M-2 108h18M8 118h10" stroke="#857A6A" stroke-width="2" stroke-linecap="round"/></g>
      <rect x="32" y="131.5" width="58" height="5" rx="2.5" fill="#B9472B"/><path d="M33 134q-5 0-6-5M89 134q5 0 6-5" stroke="#B9472B" stroke-width="5" stroke-linecap="round" fill="none"/>
      <circle cx="43" cy="140" r="3.6" fill="#2A1F1A"/><circle cx="79" cy="140" r="3.6" fill="#2A1F1A"/>`,
  },
} satisfies Record<string, IMouseActivity>;

export type MouseActivity = keyof typeof mouseActivities;
export const mouseActivityIds = Object.keys(mouseActivities) as MouseActivity[];
export const mouseHeadArtwork = `<svg viewBox="26 8 80 80" aria-hidden="true" focusable="false"><g class="r-cab-c" transform="translate(0 4)">${cabeca({ semBigode: true })}</g></svg>`;
