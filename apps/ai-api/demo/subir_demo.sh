#!/usr/bin/env bash
# Sobe as três peças da bancada de testes e para todas com Ctrl+C.
#
#   API de IA (FastAPI)          http://127.0.0.1:8100   Guardião + adaptador + Planejador
#   LLM do Montador (Node)       http://127.0.0.1:8200   agente com as ferramentas do Planejador
#   Streamlit                    http://localhost:8501   a página de testes
#
# Uso, da raiz do repositório:
#   bash apps/ai-api/demo/subir_demo.sh                  matriz e fichas DE TESTE, sem RAG
#   bash apps/ai-api/demo/subir_demo.sh --rag            liga a Nutripédia (precisa de GEMINI_API_KEY)
#   bash apps/ai-api/demo/subir_demo.sh --matriz-real    matriz e fichas do repositório (hoje bloqueia tudo)
#   bash apps/ai-api/demo/subir_demo.sh --sem-llm        não sobe a LLM (dispensa a OPENAI_API_KEY)
#
# As chaves (OPENAI_API_KEY, GEMINI_API_KEY) vêm do ambiente ou de infra/.env. Este script não lê nem
# mostra o valor delas.
set -euo pipefail

RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
cd "$RAIZ"

RAG=0; MATRIZ_REAL=0; LLM=1
for arg in "$@"; do
  case "$arg" in
    --rag) RAG=1 ;;
    --matriz-real) MATRIZ_REAL=1 ;;
    --sem-llm) LLM=0 ;;
    -h|--help) sed -n 2,16p "$0"; exit 0 ;;
    *) echo "opção desconhecida: $arg (use --help)"; exit 2 ;;
  esac
done

COM_ENV=(node infra/scripts/with-env.mjs)   # carrega infra/.env, se existir
PIDS=()
parar() {
  echo; echo "Parando..."
  for pid in "${PIDS[@]}"; do kill "$pid" 2>/dev/null || true; done
  wait 2>/dev/null || true
}
trap parar EXIT INT TERM

esperar() {  # esperar <nome> <url>
  for _ in $(seq 1 120); do
    if curl -fsS "$2" >/dev/null 2>&1; then echo "  $1 no ar ($2)"; return 0; fi
    sleep 1
  done
  echo "  $1 não respondeu em $2 (veja as mensagens acima)"; return 1
}

# ---------------------------------------------------------------- 1. API de IA
export RATATOUILLE_RAG="$RAG"
if [ "$MATRIZ_REAL" = 0 ]; then
  export RATATOUILLE_MATRIZ_POLITICAS="$RAIZ/apps/ai-api/tests/dados/matriz_politicas_teste.csv"
  export RATATOUILLE_FICHAS_DIR="$RAIZ/apps/ai-api/tests/dados/fichas"
  echo "Matriz e fichas DE TESTE (não são revisão humana)."
else
  unset RATATOUILLE_MATRIZ_POLITICAS RATATOUILLE_FICHAS_DIR
  echo "Matriz e fichas reais."
fi
EXTRAS=()
if [ "$RAG" = 1 ]; then
  echo "RAG ligado: na primeira vez baixa o modelo de embeddings e monta o índice (pode levar minutos)."
  EXTRAS=(--with "pypdf>=4" --with "sentence-transformers>=3" --with "google-genai>=1")
fi
echo "Subindo a API de IA..."
"${COM_ENV[@]}" bash -c "cd apps/ai-api && exec uv run ${EXTRAS[*]:-} uvicorn ratatouille_ai_api.main:app --host 127.0.0.1 --port 8100" &
PIDS+=($!)
esperar "API de IA" "http://127.0.0.1:8100/health"

# ---------------------------------------------------------------- 2. LLM do Montador
if [ "$LLM" = 1 ]; then
  echo "Subindo a LLM do Montador..."
  "${COM_ENV[@]}" pnpm --filter @ratatouille/montador-agent servidor &
  PIDS+=($!)
  esperar "LLM do Montador" "http://127.0.0.1:8200/health" || true
fi

# ---------------------------------------------------------------- 3. Streamlit
echo "Subindo o Streamlit..."
(cd apps/ai-api && exec uv run --with "streamlit>=1.50" streamlit run demo/streamlit_app.py \
  --server.port 8501 --server.headless true --browser.gatherUsageStats false) &
PIDS+=($!)
esperar "Streamlit" "http://127.0.0.1:8501/_stcore/health"
echo
echo "Abra http://localhost:8501 (no Codespaces: aba PORTS, porta 8501). Ctrl+C para parar tudo."
wait
