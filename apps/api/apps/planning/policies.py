from hashlib import sha256
import os
from pathlib import Path

from ratatouille_agents.agents.guardiao.integracao import FICHAS, MATRIZ_POLITICAS

from .errors import ConflitoSessao, PlanejadorIndisponivel


def versao_politicas():
    matriz = Path(os.getenv("RATATOUILLE_MATRIZ_POLITICAS") or MATRIZ_POLITICAS)
    fichas = Path(os.getenv("RATATOUILLE_FICHAS_DIR") or FICHAS)
    assinatura = sha256()
    try:
        assinatura.update(matriz.read_bytes())
        for caminho in sorted(fichas.rglob("*.md")):
            assinatura.update(caminho.relative_to(fichas).as_posix().encode("utf-8"))
            assinatura.update(sha256(caminho.read_bytes()).digest())
    except OSError:
        raise PlanejadorIndisponivel() from None
    return assinatura.hexdigest()


def validar_politicas_perfil(payload):
    if payload.get("avaliacao", {}).get("politicas_versao") != versao_politicas():
        raise ConflitoSessao()
