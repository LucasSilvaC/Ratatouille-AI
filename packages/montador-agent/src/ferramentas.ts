/**
 * As tarefas do Montador como ferramentas do AI SDK. A LLM só escolhe QUAL tarefa chamar e com quais
 * argumentos; quem decide alimentos, porções e nutrientes é o Planejador (Python), do outro lado da API.
 * Um erro da tarefa volta para a LLM como { erro }, para ela corrigir o pedido ou explicar ao usuário.
 */
import { tool } from "ai";
import { z } from "zod";

import { type ClienteMontador, ErroMontador } from "./cliente";

const refeicao = z
  .enum(["cafe_da_manha", "lanche_da_manha", "almoco", "lanche_da_tarde", "jantar"])
  .describe(
    "cafe_da_manha, lanche_da_manha, almoco, lanche_da_tarde ou jantar (com 3 refeições por dia, não há lanches)",
  );
const posicao = z
  .number()
  .int()
  .min(0)
  .max(2)
  .describe("a opção entre as 3 mostradas: 0 = opção 1, 1 = opção 2, 2 = opção 3");
const grupo = z
  .enum(["proteina", "carboidrato", "leguminosa", "legumes", "verduras", "fruta"])
  .describe(
    "o item da opção: proteina, carboidrato, leguminosa (feijão...), legumes, verduras (folhas, brócolis...) ou fruta",
  );
/** As opções vão para a LLM na visão do usuário: grupos, fontes e destaques, sem gramas nem nutrientes. */
const VISAO_USUARIO = "?visao=usuario";

export function criarFerramentas(cliente: ClienteMontador, sessaoId: string) {
  async function chamar(tarefa: string, corpo?: object) {
    try {
      return await cliente.tarefa(sessaoId, tarefa, corpo);
    } catch (e) {
      if (e instanceof ErroMontador) return { erro: e.message, status: e.status };
      throw e;
    }
  }

  return {
    opcoes_refeicao: tool({
      description:
        "Monta as 3 opções de UMA refeição para a pessoa: os alimentos e, em para_usuario, os grupos " +
        "alimentares, as fontes (vegetal, animal), os nutrientes de destaque, o pratinho e a mensagem pronta. " +
        "Use quando o usuário pedir o que comer numa refeição ou quiser ver as opções de novo.",
      inputSchema: z.object({ refeicao }),
      execute: ({ refeicao }) => chamar(`opcoes${VISAO_USUARIO}`, { refeicao }),
    }),

    plano_do_dia: tool({
      description:
        "Monta as 3 opções de TODAS as refeições do dia. Use quando o usuário pedir o cardápio do dia.",
      inputSchema: z.object({}),
      execute: () => chamar(`dia${VISAO_USUARIO}`),
    }),

    substitutos_som: tool({
      description:
        "Procura alimentos com perfil nutricional parecido com um item de uma opção, pelo mapa auto-organizável " +
        "(SOM) da TBCA. Já respeita restrições, alergias e o que a pessoa não gosta, e só devolve trocas que " +
        "mantêm a opção saudável. Use quando o usuário quiser trocar, substituir ou não tiver um alimento.",
      inputSchema: z.object({
        refeicao,
        posicao,
        grupo,
        n: z.number().int().min(1).max(10).optional(),
      }),
      execute: ({ refeicao, posicao, grupo, n }) =>
        chamar("substitutos", { refeicao, posicao, grupo, n: n ?? 5 }),
    }),

    trocar_item: tool({
      description:
        "Troca o item `grupo` da opção pelo alimento `codigo_novo` e devolve a opção refeita (com para_usuario). " +
        "codigo_novo TEM de ser o código de um alimento devolvido por substitutos_som nesta conversa.",
      inputSchema: z.object({ refeicao, posicao, grupo, codigo_novo: z.string().min(1) }),
      execute: (pedido) => chamar(`trocar${VISAO_USUARIO}`, pedido),
    }),

    registrar_escolha: tool({
      description:
        "Registra a opção que o usuário DISSE que escolheu; o Avaliador aprende com isso para os próximos dias. " +
        "Só use depois de o usuário dizer qual opção escolheu.",
      inputSchema: z.object({ refeicao, posicao }),
      execute: (pedido) => chamar("escolher", pedido),
    }),

    resumo_do_dia: tool({
      description:
        "Quantos alimentos diferentes e de quantos grupos alimentares a pessoa consumiu hoje, nas refeições " +
        "que ela já escolheu (registrar_escolha), com a mensagem pronta. Use no fim do dia ou quando perguntarem.",
      inputSchema: z.object({}),
      execute: () => chamar("resumo-dia"),
    }),

    explicar_preferencias: tool({
      description:
        "O que o Avaliador já aprendeu sobre a pessoa numa refeição: os tipos de alimento que ela tende a " +
        "escolher (prefere) e a deixar de lado (evita). Use quando perguntarem por que as opções são essas.",
      inputSchema: z.object({ refeicao }),
      execute: ({ refeicao }) => chamar("explicar", { refeicao }),
    }),

    evitar_alimento: tool({
      description:
        "A pessoa pediu para NÃO ver mais um alimento (ex.: 'não quero mais limão', 'tira o jiló'). O alimento " +
        "sai de todas as opções e trocas a partir de agora e fica salvo no perfil de preferências. Passe só o " +
        "termo que a pessoa disse; não expanda categorias ('ácidos', 'frutas cítricas') em uma lista de alimentos.",
      inputSchema: z.object({
        termo: z
          .string()
          .min(2)
          .max(40)
          .describe("o alimento exatamente como a pessoa disse, ex.: limão"),
      }),
      execute: ({ termo }) => chamar("evitar", { termo }),
    }),

    preferir_menos: tool({
      description:
        "A pessoa gosta pouco de um alimento, mas não pediu para tirar (ex.: 'não curto muito batata'). O " +
        "alimento continua permitido e passa a aparecer menos; repetir o pedido diminui mais (até 3 vezes).",
      inputSchema: z.object({
        termo: z
          .string()
          .min(2)
          .max(40)
          .describe("o alimento exatamente como a pessoa disse, ex.: batata"),
      }),
      execute: ({ termo }) => chamar("ver-menos", { termo }),
    }),

    novo_dia: tool({
      description:
        "Passa para o dia seguinte (ou para a data dada): o Montador sorteia outros alimentos.",
      inputSchema: z.object({ data: z.iso.date().optional().describe("AAAA-MM-DD") }),
      execute: ({ data }) => chamar("novo-dia", data ? { data } : {}),
    }),
  };
}

export type FerramentasMontador = ReturnType<typeof criarFerramentas>;
