/**
 * Friendly display of catalog foods (TACO/TBCA names such as
 * "Carne, porco, pernil, frita (c/ óleo de soja), c/ sal"): a short name and an emoji.
 * Display only; the full name stays the reference everywhere else.
 */

function normalize(text: string): string {
  return text
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase();
}

function withoutParentheses(name: string): string {
  return name.replace(/\s*\([^)]*\)/g, "").replace(/\s*\([^)]*$/, "");
}

function nameParts(name: string): string[] {
  return withoutParentheses(name)
    .split(",")
    .map((part) => part.trim())
    .filter(Boolean);
}

/** Ordered: dishes before their ingredients, specific proteins before the generic "carne". */
const EMOJI_RULES: readonly [RegExp, string][] = [
  [/sushi/, "🍣"],
  [/macarrao|canelone|ravioli|capeleti|rondele|lasanha|nhoque/, "🍝"],
  [/cuscuz|milho|pamonha|canjica|polenta/, "🌽"],
  [/camarao|crustaceo/, "🦐"],
  [/lula|polvo/, "🦑"],
  [/mexilhao|molusco|ostra/, "🦪"],
  [/peixe|bacalhau|atum|sardinha|salmao|tilapia/, "🐟"],
  [/frango|peru|pato|ganso|galinhada/, "🍗"],
  [/hamburguer/, "🍔"],
  [/porco|linguica|presunto|bacon|calabresa|lombo/, "🥓"],
  [/ovo/, "🥚"],
  [/carne|boi|bovin|cabrito|ovino|ovelha|quibe|figado/, "🥩"],
  [/iogurte/, "🥣"],
  [/leite/, "🥛"],
  [/queijo|requeijao|mucarela|ricota/, "🧀"],
  [/croissant/, "🥐"],
  [/tapioca|arepa|beiju/, "🫓"],
  [/pao|torrada|bisnaguinha/, "🍞"],
  [/aveia|granola|cereal/, "🥣"],
  [/arroz/, "🍚"],
  [/mandioca|aipim|macaxeira|inhame|cara|batata doce|batata-doce/, "🍠"],
  [/batata|mandioquinha|baroa/, "🥔"],
  [/feijao|fava|lentilha|grao de bico|grao-de-bico|ervilha|soja/, "🫘"],
  [/banana/, "🍌"],
  [/maca/, "🍎"],
  [/pera/, "🍐"],
  [/abacaxi/, "🍍"],
  [/uva/, "🍇"],
  [/laranja|tangerina|mexerica/, "🍊"],
  [/morango/, "🍓"],
  [/manga/, "🥭"],
  [/melancia/, "🍉"],
  [/melao/, "🍈"],
  [/limao/, "🍋"],
  [/coco/, "🥥"],
  [/abacate/, "🥑"],
  [/kiwi/, "🥝"],
  [/cereja|acerola/, "🍒"],
  [/pessego/, "🍑"],
  [/brocolis|couve-flor|couve flor/, "🥦"],
  [/cenoura/, "🥕"],
  [/tomate/, "🍅"],
  [/pepino|maxixe|chuchu|abobrinha/, "🥒"],
  [/berinjela/, "🍆"],
  [/pimentao/, "🫑"],
  [/abobora|moranga|jerimum/, "🎃"],
  [/cebola/, "🧅"],
  [/alho/, "🧄"],
  [/alface|rucula|agriao|couve|espinafre|repolho|chicoria|folha/, "🥬"],
  [/salada|legume|vegeta/, "🥗"],
  [/cafe/, "☕"],
];

const GROUP_EMOJI: Record<string, string> = {
  proteina: "🍗",
  carboidrato: "🍚",
  leguminosa: "🫘",
  legumes: "🥗",
  fruta: "🍎",
};

export function emojiAlimentoPorNome(nome: string): string | undefined {
  const key = normalize(nameParts(nome).slice(0, 2).join(" "));
  return EMOJI_RULES.find(([pattern]) => pattern.test(key))?.[1];
}

export function emojiAlimento(nome: string, grupo?: string): string {
  return emojiAlimentoPorNome(nome) ?? GROUP_EMOJI[normalize(grupo ?? "")] ?? "🍽️";
}

function capitalize(text: string): string {
  return text.charAt(0).toUpperCase() + text.slice(1);
}

const KEEP_QUALIFIER = new Set([
  "feijao",
  "arroz",
  "iogurte",
  "queijo",
  "linguica",
  "batata",
  "salada",
]);

export function nomeCurtoAlimento(nome: string): string {
  const [head = nome, next] = nameParts(nome);
  const qualifier = next && !/^(c|s)\//.test(next) && !/\d/.test(next) ? next : undefined;
  const headKey = normalize(head);
  if (!qualifier) return head;

  const qualifierKey = normalize(qualifier);
  if (headKey === "crustaceo" || headKey === "molusco") return capitalize(qualifier);
  if (headKey === "carne") {
    if (/^(boi|bovina)$/.test(qualifierKey)) return "Carne bovina";
    if (/^(frango|peru|pato|ganso)$/.test(qualifierKey)) return capitalize(qualifier);
    return `Carne de ${qualifier}`;
  }
  if (headKey === "salada") return `Salada de ${qualifier}`;
  if (headKey === "pao") return qualifierKey === "trigo" ? head : capitalize(qualifier);
  if (KEEP_QUALIFIER.has(headKey)) return `${head} ${qualifier}`;
  return head;
}
