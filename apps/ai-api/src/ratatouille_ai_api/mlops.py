"""
MLOps da API de IA: de onde veio cada resposta (versões), o que aconteceu (eventos), o que o bandit aprendeu
(estado por pessoa, em disco) e como o serviço está indo (métricas).

Tudo em disco fica em RATATOUILLE_MLOPS_DIR. Sem essa variável nada é gravado (os testes e a bancada
continuam como antes) e só as métricas em memória funcionam.

  RATATOUILLE_MLOPS_DIR/
    estado/<pessoa>.json          estado do Avaliador (A e b do LinUCB por refeição e os pedidos da conversa)
    eventos/AAAA-MM-DD.jsonl      um evento por linha (UTC)

Privacidade (LGPD): a pessoa aparece só como pseudônimo, sha256(RATATOUILLE_MLOPS_SAL + chave_pessoa)
truncado; sem chave_pessoa não há pseudônimo nem estado salvo. Os eventos não guardam o cadastro, as
declarações de saúde, as restrições, os termos pedidos na conversa nem o texto do Guardião: só status,
códigos de alimentos da TBCA, posições, notas e tempos.

Versões (linhagem): o hash de cada arquivo que decide o cardápio (matriz, fichas, despensa, TBCA, SOM,
alimentos regionais), os modelos e o commit. Cada sessão guarda o "id" das versões com que foi criada, e
cada evento leva esse id: dá para saber com que matriz e que dados um cardápio saiu.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import threading
from collections import Counter, deque
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

_TRAVA = threading.Lock()
RAIZ_REPO = Path(__file__).resolve().parents[4]


def _dados_planejador() -> Path:
    import ratatouille_recommendation
    return Path(ratatouille_recommendation.__file__).resolve().parent / "dados"



# ---------------------------------------------------------------------------------------------- pasta
def pasta() -> Path | None:
    """A pasta de MLOps, ou None se RATATOUILLE_MLOPS_DIR não foi definida (nada é gravado)."""
    valor = os.environ.get("RATATOUILLE_MLOPS_DIR", "").strip()
    return Path(valor) if valor else None


def pseudonimo(chave_pessoa: str | None) -> str | None:
    """sha256(sal + chave) com 16 caracteres; None sem chave (a pessoa não é ligada entre sessões)."""
    if not chave_pessoa:
        return None
    sal = os.environ.get("RATATOUILLE_MLOPS_SAL", "")
    return hashlib.sha256(f"{sal}|{chave_pessoa}".encode()).hexdigest()[:16]


# --------------------------------------------------------------------------------------------- versões
def _hash_bytes(dados: bytes) -> str:
    return hashlib.sha256(dados).hexdigest()[:12]


def hash_arquivo(caminho: Path) -> str:
    return _hash_bytes(caminho.read_bytes()) if caminho.is_file() else "ausente"


def hash_pasta(pasta_: Path, padrao: str = "*.md") -> str:
    """Hash dos nomes relativos e do conteúdo de todos os arquivos da pasta (ordem fixa)."""
    if not pasta_.is_dir():
        return "ausente"
    h = hashlib.sha256()
    for arq in sorted(pasta_.rglob(padrao)):
        h.update(str(arq.relative_to(pasta_)).encode())
        h.update(arq.read_bytes())
    return h.hexdigest()[:12]


_COMMIT: str | None = None


def commit() -> str:
    """GIT_COMMIT (na imagem Docker) ou o commit do repositório; "desconhecido" fora de um repositório."""
    global _COMMIT
    if os.environ.get("GIT_COMMIT"):
        return os.environ["GIT_COMMIT"][:12]
    if _COMMIT is None:
        try:
            _COMMIT = subprocess.run(["git", "rev-parse", "--short=12", "HEAD"], cwd=RAIZ_REPO,
                                     capture_output=True, text=True, timeout=5,
                                     check=True).stdout.strip() or "desconhecido"
        except (OSError, subprocess.SubprocessError):
            _COMMIT = "desconhecido"
    return _COMMIT


def _modelos() -> dict:
    modelos: dict = {"llm_montador": os.environ.get("MONTADOR_LLM_MODELO", "gpt-4o-mini")}
    try:
        from ratatouille_agents.tools.nutripedia import config
        modelos["embedding_rag"] = config.MODELO_EMBEDDING
    except Exception:  # noqa: BLE001 - versão é informativa: nunca derruba a API
        modelos["embedding_rag"] = "desconhecido"
    try:
        from ratatouille_agents.tools.nutripedia.resposta import MODELOS
        modelos["llm_rag"] = list(MODELOS)
    except Exception:  # noqa: BLE001
        modelos["llm_rag"] = "desconhecido"
    return modelos


def versoes(caminho_matriz: Path, pasta_fichas: Path) -> dict:
    """As versões de tudo o que decide um cardápio, e um id curto que resume todas."""
    base = _dados_planejador()
    dados = {
        "matriz": hash_arquivo(caminho_matriz),
        "fichas": hash_pasta(pasta_fichas),
        "despensa": hash_arquivo(base / "despensa.csv"),
        "tbca": hash_arquivo(base / "tbca_som.csv"),
        "som": hash_arquivo(base / "som_tbca.npz"),
        "regionais": hash_arquivo(base / "alimentos_regionais.csv"),
    }
    v = {"commit": commit(), "dados": dados, "modelos": _modelos(),
         "rag_ligado": os.environ.get("RATATOUILLE_RAG") == "1"}
    v["id"] = _hash_bytes(json.dumps(v, sort_keys=True).encode())
    return v


# --------------------------------------------------------------------------------------------- eventos
def registrar(tipo: str, **campos) -> None:
    """Acrescenta um evento ao arquivo do dia. Sem pasta configurada, não faz nada; um erro de disco nunca
    derruba a resposta."""
    base = pasta()
    if base is None:
        return
    agora = datetime.now(UTC)
    linha = json.dumps({"ts": agora.isoformat(timespec="milliseconds"), "tipo": tipo, **campos},
                       ensure_ascii=False, default=str)
    try:
        destino = base / "eventos" / f"{agora.date().isoformat()}.jsonl"
        with _TRAVA:
            destino.parent.mkdir(parents=True, exist_ok=True)
            with destino.open("a", encoding="utf-8") as f:
                f.write(linha + "\n")
    except OSError:
        pass


def ler_eventos(base: Path) -> list[dict]:
    """Todos os eventos da pasta, em ordem de arquivo (dia) e de linha."""
    eventos = []
    for arq in sorted((base / "eventos").glob("*.jsonl")):
        for linha in arq.read_text(encoding="utf-8").splitlines():
            if linha.strip():
                eventos.append(json.loads(linha))
    return eventos


# ------------------------------------------------------------------------------------- estado do bandit
def _caminho_estado(pessoa: str) -> Path | None:
    base = pasta()
    return base / "estado" / f"{pessoa}.json" if base is not None else None


def carregar_estado(pessoa: str | None) -> dict | None:
    """O estado salvo da pessoa, ou None (sem pasta, sem pseudônimo ou sem arquivo)."""
    if pessoa is None:
        return None
    caminho = _caminho_estado(pessoa)
    if caminho is None or not caminho.is_file():
        return None
    return json.loads(caminho.read_text(encoding="utf-8"))


def salvar_estado(pessoa: str | None, estado: dict) -> bool:
    """Grava o estado (troca atômica do arquivo). Devolve se gravou."""
    if pessoa is None:
        return False
    caminho = _caminho_estado(pessoa)
    if caminho is None:
        return False
    try:
        caminho.parent.mkdir(parents=True, exist_ok=True)
        temporario = caminho.with_suffix(".tmp")
        temporario.write_text(json.dumps(estado, ensure_ascii=False, default=_padrao), encoding="utf-8")
        temporario.replace(caminho)
        return True
    except OSError:
        return False


def _padrao(x):
    if isinstance(x, np.ndarray):
        return x.tolist()
    if isinstance(x, np.generic):
        return x.item()
    return str(x)


# ---------------------------------------------------------------------------- resumo das opções mostradas
def resumo_mostradas(tabela) -> dict:
    """As 3 opções de uma refeição só com códigos da TBCA, nota, bem-estar e novidade (para os eventos)."""
    return {"codigos": [list(c) for c in tabela["codigos"]],
            "notas": [round(float(n), 4) for n in tabela["nota"]],
            "bem_estar": [round(float(b), 4) for b in tabela["bem_estar"]],
            "novidade": [bool(n) for n in tabela["novidade"]]}


# --------------------------------------------------------------------------------- métricas em memória
class Metricas:
    """Contadores desde que o processo subiu (somem ao reiniciar; o histórico fica nos eventos)."""

    def __init__(self, janela: int = 2000):
        self._trava = threading.Lock()
        self._janela = janela
        self.reiniciar()

    def reiniciar(self):
        self.inicio = datetime.now(UTC)
        self.requisicoes: Counter = Counter()
        self.latencias: dict[str, deque] = {}
        self.guardiao: Counter = Counter()
        self.escolhas: Counter = Counter()
        self.escolhas_maior_nota = 0
        self.refeicoes_mostradas = 0
        self.sem_opcoes = 0
        self.estados_recuperados = 0

    def requisicao(self, rota: str, status: int, ms: float):
        with self._trava:
            self.requisicoes[f"{rota} {status}"] += 1
            self.latencias.setdefault(rota, deque(maxlen=self._janela)).append(ms)

    def contar(self, campo: str, chave=None):
        with self._trava:
            if chave is None:
                setattr(self, campo, getattr(self, campo) + 1)
            else:
                getattr(self, campo)[str(chave)] += 1

    def resumo(self) -> dict:
        with self._trava:
            latencia = {rota: {"n": len(v), "p50_ms": round(float(np.percentile(v, 50)), 1),
                               "p95_ms": round(float(np.percentile(v, 95)), 1)}
                        for rota, v in self.latencias.items() if v}
            total = sum(self.escolhas.values())
            return {
                "desde": self.inicio.isoformat(timespec="seconds"),
                "requisicoes": dict(self.requisicoes),
                "latencia": latencia,
                "guardiao_status": dict(self.guardiao),
                "refeicoes_mostradas": self.refeicoes_mostradas,
                "refeicoes_sem_opcao_segura": self.sem_opcoes,
                "escolhas_por_posicao": dict(self.escolhas),
                # quanto a pessoa concorda com o Avaliador: escolheu a opção que ele avaliou melhor
                "taxa_escolha_maior_nota": round(self.escolhas_maior_nota / total, 3) if total else None,
                "estados_recuperados": self.estados_recuperados,
            }


METRICAS = Metricas()
