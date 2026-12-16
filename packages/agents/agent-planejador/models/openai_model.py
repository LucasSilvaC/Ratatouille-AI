"""Adaptador OpenAI; nenhuma regra nutricional depende deste SDK."""

from openai import OpenAI, OpenAIError

from .base import ChamadaFerramenta, RespostaModelo

MODELO_PADRAO = "gpt-4o-mini"


class ErroModelo(RuntimeError):
    """Falha do provedor com mensagem apropriada ao consumidor, sem dados sensíveis."""


class ModeloOpenAI:
    def __init__(self, cliente: OpenAI | None = None, modelo: str = MODELO_PADRAO):
        self._cliente = cliente or OpenAI(timeout=30.0, max_retries=2)
        self._proprio = cliente is None
        self.modelo = modelo

    def responder(
        self, mensagens: list[dict], ferramentas: list[dict]
    ) -> RespostaModelo:
        try:
            resposta = self._cliente.chat.completions.create(
                model=self.modelo,
                messages=mensagens,
                tools=[{"type": "function", "function": f} for f in ferramentas],
                temperature=0,
                parallel_tool_calls=False,
                store=False,
            )
        except OpenAIError as erro:
            raise ErroModelo(
                "Não foi possível consultar o modelo. Tente novamente mais tarde."
            ) from erro
        if not resposta.choices:
            raise ErroModelo("O modelo não devolveu uma resposta.")
        mensagem = resposta.choices[0].message
        chamadas = tuple(
            ChamadaFerramenta(c.id, c.function.name, c.function.arguments)
            for c in mensagem.tool_calls or ()
            if c.type == "function"
        )
        return RespostaModelo(mensagem.content or mensagem.refusal, chamadas)

    def close(self) -> None:
        if self._proprio:
            self._cliente.close()
