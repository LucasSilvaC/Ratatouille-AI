"""Cifra sessões, perfis e planejamentos sem acessar as chaves do questionário."""

import base64
import json
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from django.conf import settings


TIPOS_DOCUMENTO = frozenset({"perfil", "plano_diario"})


def _cifra(info=b"ratatouille/planning/session/v1"):
    chave = HKDF(
        algorithm=hashes.SHA256(), length=32, salt=None,
        info=info,
    ).derive(settings.SECRET_KEY.encode("utf-8"))
    return AESGCM(chave)


def _contexto(sessao_id, owner_id):
    return json.dumps([1, str(sessao_id), str(owner_id)], separators=(",", ":")).encode()


def _contexto_documento(tipo, registro_id, owner_id):
    return json.dumps([1, tipo, str(registro_id), str(owner_id)], separators=(",", ":")).encode()


def _validar_tipo_documento(tipo):
    if tipo not in TIPOS_DOCUMENTO:
        raise ValueError("Tipo de documento inválido.")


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


def selar_documento(payload, *, tipo, registro_id, owner_id):
    _validar_tipo_documento(tipo)
    conteudo = json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")
    nonce = os.urandom(12)
    cifra = _cifra(f"ratatouille/planning/{tipo}/v1".encode("ascii"))
    cifrado = cifra.encrypt(nonce, conteudo, _contexto_documento(tipo, registro_id, owner_id))
    return base64.b64encode(nonce + cifrado).decode("ascii")


def abrir_documento(ciphertext, *, tipo, registro_id, owner_id):
    _validar_tipo_documento(tipo)
    try:
        conteudo = base64.b64decode(ciphertext, validate=True)
        cifra = _cifra(f"ratatouille/planning/{tipo}/v1".encode("ascii"))
        texto = cifra.decrypt(conteudo[:12], conteudo[12:], _contexto_documento(tipo, registro_id, owner_id))
        return json.loads(texto)
    except (ValueError, TypeError, InvalidTag, UnicodeDecodeError):
        raise ValueError("Registro indisponível; gere um novo registro.") from None
