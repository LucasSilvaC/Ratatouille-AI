"""Cifra sessões recuperáveis sem acessar as chaves do questionário."""

import base64
import json
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from django.conf import settings


def _cifra():
    chave = HKDF(
        algorithm=hashes.SHA256(), length=32, salt=None,
        info=b"ratatouille/planning/session/v1",
    ).derive(settings.SECRET_KEY.encode("utf-8"))
    return AESGCM(chave)


def _contexto(sessao_id, owner_id):
    return json.dumps([1, str(sessao_id), str(owner_id)], separators=(",", ":")).encode()


def selar_sessao(payload, *, sessao_id, owner_id):
    conteudo = json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")
    nonce = os.urandom(12)
    cifrado = _cifra().encrypt(nonce, conteudo, _contexto(sessao_id, owner_id))
    return base64.b64encode(nonce + cifrado).decode("ascii")


def abrir_sessao(ciphertext, *, sessao_id, owner_id):
    try:
        conteudo = base64.b64decode(ciphertext, validate=True)
        texto = _cifra().decrypt(conteudo[:12], conteudo[12:], _contexto(sessao_id, owner_id))
        return json.loads(texto)
    except (ValueError, TypeError, InvalidTag, UnicodeDecodeError):
        raise ValueError("Sessão indisponível; crie uma nova sessão.") from None
