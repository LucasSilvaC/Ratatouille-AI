"""Serve o formulário local e encaminha cadastros ao backend Python."""

from __future__ import annotations

from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
from threading import Lock
from typing import TYPE_CHECKING
from urllib.parse import urlsplit

from pydantic import ValidationError

if TYPE_CHECKING:
    from ratatouille_agents.tools.nutripedia.resposta import Resposta


PASTA_PROTOTIPO = Path(__file__).resolve().parent
PASTA_AGENTS = PASTA_PROTOTIPO.parents[1]
sys.path.insert(0, str(PASTA_AGENTS / "src"))

from ratatouille_agents.agents.guardiao_api import analisar_cadastro  # noqa: E402
from ratatouille_agents.agents.guardiao_llm import (  # noqa: E402
    ExtratorPoliticaOpenAI,
)


ENDERECO = "127.0.0.1"
PORTA = 8765
TAMANHO_MAXIMO = 64 * 1024


class ConsultorNutripediaLocal:
    """Carrega o índice e o Gemini apenas quando o Guardião precisar consultar."""

    def __init__(self) -> None:
        self._nutripedia = None
        self._gerador = None
        self._lock = Lock()

    def __call__(self, pergunta: str) -> Resposta:
        from ratatouille_agents.tools.nutripedia import (
            GeradorGemini,
            criar_nutripedia,
            responder,
        )
        from ratatouille_agents.tools.nutripedia.config import obter_chave_gemini

        with self._lock:
            if self._nutripedia is None:
                chave = obter_chave_gemini()
                if not chave:
                    raise RuntimeError("GEMINI_API_KEY não configurada")
                self._nutripedia = criar_nutripedia()
                self._gerador = GeradorGemini(chave)

            return responder(self._nutripedia, self._gerador, pergunta)


consultor_nutripedia = ConsultorNutripediaLocal()
extrator_politica = ExtratorPoliticaOpenAI()


class GuardiaoRequestHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(PASTA_PROTOTIPO), **kwargs)

    def do_GET(self) -> None:
        caminho = urlsplit(self.path).path
        if caminho not in {"/", "/cadastro.html"}:
            self.enviar_json(404, {"erro": "ROTA_NAO_ENCONTRADA"})
            return
        self.path = "/cadastro.html"
        super().do_GET()

    def do_POST(self) -> None:
        if urlsplit(self.path).path != "/api/guardiao":
            self.enviar_json(404, {"erro": "ROTA_NAO_ENCONTRADA"})
            return

        tamanho = self.headers.get("Content-Length")
        try:
            tamanho_bytes = int(tamanho) if tamanho is not None else 0
        except ValueError:
            self.enviar_json(400, {"erro": "CONTENT_LENGTH_INVALIDO"})
            return
        if tamanho_bytes <= 0:
            self.enviar_json(400, {"erro": "CORPO_VAZIO"})
            return
        if tamanho_bytes > TAMANHO_MAXIMO:
            self.enviar_json(413, {"erro": "CORPO_MUITO_GRANDE"})
            return

        try:
            dados = json.loads(self.rfile.read(tamanho_bytes).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self.enviar_json(400, {"erro": "JSON_INVALIDO"})
            return
        if not isinstance(dados, dict):
            self.enviar_json(400, {"erro": "CADASTRO_DEVE_SER_OBJETO_JSON"})
            return

        try:
            resultado = analisar_cadastro(
                dados,
                consultor_nutripedia=consultor_nutripedia,
                extrator_politica=extrator_politica,
            )
        except ValidationError as erro:
            self.enviar_json(
                422,
                {
                    "erro": "CADASTRO_INVALIDO",
                    "detalhes": erro.errors(include_url=False),
                },
            )
            return

        self.enviar_json(200, resultado.model_dump(mode="json"))

    def enviar_json(self, status: int, dados: dict) -> None:
        corpo = json.dumps(dados, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corpo)


def main() -> None:
    with ThreadingHTTPServer((ENDERECO, PORTA), GuardiaoRequestHandler) as servidor:
        print(f"Guardião local em http://{ENDERECO}:{PORTA}")
        print("Pressione Ctrl+C para encerrar.")
        try:
            servidor.serve_forever()
        except KeyboardInterrupt:
            print("\nServidor encerrado.")


if __name__ == "__main__":
    main()
