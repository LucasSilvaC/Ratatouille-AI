"""Saída JSON comum à conversa, CLI e API."""

from datetime import date
import json

import numpy as np


def _padrao(valor):
    if isinstance(valor, np.generic):
        return valor.item()
    if isinstance(valor, np.ndarray):
        return valor.tolist()
    if isinstance(valor, date):
        return valor.isoformat()
    raise TypeError(f"tipo não serializável: {type(valor).__name__}")


def para_json(valor) -> str:
    return json.dumps(valor, default=_padrao, ensure_ascii=False, allow_nan=False)
