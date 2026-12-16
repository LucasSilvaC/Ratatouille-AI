# Web-app

Aplicação Next.js em `apps/web`. Execute `pnpm dev` pela raiz e abra
http://localhost:3000. O planejamento em `/` e `/formulario` usa o Django
autenticado e seu PostgreSQL. Consulte a [integração atual](../../docs/frontend-planning.md).

Veja também a [demo histórica e seus cenários mockados](../../docs/frontend-demo.md).
Uma demonstração pública das telas atuais está disponível pelo botão **Ir para o app**
na documentação: `/documentacao/app` e `/documentacao/app/formulario`. Usa uma cópia
do perfil de exemplo e três semanas prontas, sem login ou chamadas ao Django.
Perfil salvo, planos e posição do ciclo ficam no `localStorage` de cada navegador;
remover a chave `ratatouille-documentacao:v1` do armazenamento local restaura o exemplo. Alterações alimentares ou de medidas
impedem reutilizar os cardápios até restaurar o perfil original. Trocas de alimentos
e o painel de preferências do agente ficam fora desta demonstração.
Para inicialização local, use os comandos da raiz e consulte o
[guia central de infraestrutura](../../infra/README.md), o [README principal](../../README.md)
e [a arquitetura geral](../../docs/architecture.md). Variáveis locais ficam em
`infra/.env`; não crie um segundo arquivo de ambiente dentro do app.

## Componentes e fundos

Os componentes em `src/components/atoms` usam os tokens semânticos de
`src/app/globals.css`. A referência visual é `design/proposta.html`: títulos em
Bricolage Grotesque, texto em Plus Jakarta Sans, superfícies morim/papel e ações
em barro. As fontes são servidas localmente pelo Fontsource.

`FoodBackground` é uma camada decorativa reutilizável com as variantes
`yakisoba`, `suco`, `acai`, `feijoada` e `letrinhas`. O pai precisa ter altura,
posicionamento relativo e isolamento:

```tsx
import { FoodBackground } from "@/components/atoms/food-background";

<section className="text-primary-foreground relative isolate overflow-hidden rounded-3xl px-6 py-16">
  <FoodBackground variant="acai" />
  <h1>Sua semana, do seu jeito.</h1>
</section>;
```

Os desenhos estáticos em `food-background/artwork.ts` preservam os SVGs e as
sementes do HTML de referência. O CSS ao lado preserva os movimentos de mexer,
borbulhar, ferver, desenhar a calda e boiar. A reação ao cursor fica restrita a
dispositivos com ponteiro preciso. `prefers-reduced-motion` desativa os movimentos;
`animated={false}` desativa toda animação, `interactive={false}` desativa a reação
ao cursor e `veil={false}` remove o véu de leitura. O componente é decorativo e
não recebe foco nem intercepta cliques.

`FoodBackgroundSwitcher`, em `components/molecules`, compõe o fundo e os controles
de seleção/animação, disponíveis na galeria `/componentes`.

A rota `/` abre o planejamento semanal autenticado, com saudação pelo `nome`
consultado na API de usuários Django (fallback para `username`). O calendário shadcn em `components/atoms`
permite escolher datas; a grade mostra os sete dias e os detalhes do dia selecionado.
O fundo usa a variante `suco` (acerola). Sem perfil, a ação de gerar encaminha ao
formulário; com perfil apto, gera a semana vazia ou apenas o dia ausente em uma
semana parcial. Dias existentes são preservados. Falhas de carregamento permitem
tentar novamente, sem substituir os dados exibidos por uma semana vazia.

## Loadings do ratinho

`LoadingIndicator` compõe o átomo decorativo `MouseLoader` com mensagem acessível.
As variantes de `design/proposta-loading.html` são `parade` (desfile), `single`
(travessia individual) e `scene` (cena no prato, padrão). As nove atividades e
seus SVGs ficam em `components/atoms/mouse-loader/artwork.ts`; os movimentos
ficam no CSS ao lado. `compact` usa apenas a cabeça animada.

```tsx
<LoadingIndicator variant="parade" message="Montando sua semana…" />
<LoadingIndicator variant="single" />
<LoadingIndicator variant="scene" animated={false} />
<LoadingIndicator compact message="Salvando alterações…" />
<Button variant="mouse" loading={busy} loadingLabel="Salvando…" onClick={save}>
  Salvar
</Button>
```

O chamador controla `loading` durante a operação real (por exemplo, com
`useTransition` ou `useActionState`). O botão fica desabilitado e expõe
`aria-busy` enquanto carrega; `loadingLabel` é opcional. As variantes existentes
também aceitam essas propriedades. Não há atraso artificial no componente.

Os loadings respeitam `prefers-reduced-motion` e `animated={false}`; as cenas
pausam quando saem da tela ou a aba é ocultada. Mensagens informadas pelo
chamador são preservadas durante a troca de atividade. A galeria em
`/componentes` apresenta as três variantes e uma ação demonstrativa de botão.
