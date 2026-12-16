import pytest

from ratatouille_agents.agents.planejador import (
    ConversaPlanejador,
    ExecutorPlanejador,
    Planejador,
)
from ratatouille_agents.agents.planejador.models.base import (
    ChamadaFerramenta,
    RespostaModelo,
)
from test_conversa import ModeloRoteirizado
from test_planejador_executor import PERFIL, despensa_controlada


def agente():
    return Planejador(
        PERFIL, despensa=despensa_controlada(), avisos=["AVISO OBRIGATÓRIO"]
    )


def test_resultado_preserva_avisos_e_dados_independentemente_do_texto():
    modelo = ModeloRoteirizado(
        RespostaModelo(chamadas=(ChamadaFerramenta("1", "metas", "{}"),)),
        RespostaModelo(texto="Texto livre sem aviso"),
    )
    resultado = ConversaPlanejador(ExecutorPlanejador(agente()), modelo).responder(
        "Metas"
    )
    assert resultado.avisos == ("AVISO OBRIGATÓRIO",)
    assert resultado.dados[0].ferramenta == "metas"
    assert resultado.dados[0].resultado["dia"]["energia_kcal"] > 0


def test_escolha_exige_confirmacao_consumivel_fora_do_modelo():
    planejador = agente()
    planejador.opcoes("almoco")
    antes = planejador.estado()
    modelo = ModeloRoteirizado(
        RespostaModelo(
            chamadas=(
                ChamadaFerramenta("1", "escolher", '{"refeicao":"almoco","posicao":0}'),
            )
        )
    )
    conversa = ConversaPlanejador(ExecutorPlanejador(planejador), modelo)
    resultado = conversa.responder("Ainda não escolhi")
    assert planejador.estado() == antes
    pendente = resultado.acoes_pendentes[0]
    confirmado = conversa.confirmar(pendente.id)
    assert planejador.estado() != antes
    assert confirmado.dados[0].resultado["registrado"] is True
    with pytest.raises(ValueError):
        conversa.confirmar(pendente.id)


def test_confirmacao_recusa_opcoes_desatualizadas_e_argumentos_alterados_na_copia():
    planejador = agente()
    planejador.opcoes("almoco")
    modelo = ModeloRoteirizado(
        RespostaModelo(
            chamadas=(
                ChamadaFerramenta("1", "escolher", '{"refeicao":"almoco","posicao":0}'),
            )
        )
    )
    conversa = ConversaPlanejador(ExecutorPlanejador(planejador), modelo)
    pendente = conversa.responder("Escolhi").acoes_pendentes[0]
    pendente.argumentos["posicao"] = 999
    planejador.novo_dia()
    with pytest.raises(ValueError, match="mudaram"):
        conversa.confirmar(pendente.id)


def test_historico_limita_turnos_sem_perder_system_ou_pares_de_ferramenta():
    modelo = ModeloRoteirizado(*(RespostaModelo(texto="Olá") for _ in range(5)))
    conversa = ConversaPlanejador(ExecutorPlanejador(agente()), modelo, max_turnos=2)
    for _ in range(5):
        conversa.responder("Olá")
    mensagens = modelo.pedidos[-1][0]
    assert mensagens[0]["role"] == "system"
    assert sum(m["role"] == "user" for m in mensagens) == 2


def test_turno_excessivo_nao_chega_ao_modelo_e_permite_recuperar():
    modelo = ModeloRoteirizado(RespostaModelo(texto="Recuperado"))
    conversa = ConversaPlanejador(
        ExecutorPlanejador(agente()), modelo, max_caracteres=8000
    )
    assert conversa.responder("x" * 9000).limite_atingido
    assert not modelo.pedidos
    assert conversa.responder("Olá").texto == "Recuperado"


def test_falha_do_provedor_descarta_turno_sem_deixar_chamadas_orfas():
    modelo = ModeloRoteirizado(
        RespostaModelo(chamadas=(ChamadaFerramenta("1", "metas", "{}"),)),
    )
    conversa = ConversaPlanejador(ExecutorPlanejador(agente()), modelo)
    with pytest.raises(StopIteration):
        conversa.responder("Metas")
    modelo.respostas = iter([RespostaModelo(texto="Recuperado")])
    assert conversa.responder("Olá").texto == "Recuperado"
    assert not any(m["role"] == "tool" for m in modelo.pedidos[-1][0])


def test_varias_mutacoes_na_mesma_resposta_nao_substituem_confirmacao():
    modelo = ModeloRoteirizado(
        RespostaModelo(
            chamadas=(
                ChamadaFerramenta("1", "novo_dia", "{}"),
                ChamadaFerramenta("2", "novo_dia", "{}"),
            )
        )
    )
    conversa = ConversaPlanejador(ExecutorPlanejador(agente()), modelo)
    resultado = conversa.responder("Amanhã")
    assert len(resultado.acoes_pendentes) == 1
    assert "erro" in resultado.dados[1].resultado


def test_alterar_copia_da_proposta_nao_altera_comando_confirmado():
    planejador = agente()
    planejador.opcoes("almoco")
    modelo = ModeloRoteirizado(
        RespostaModelo(
            chamadas=(
                ChamadaFerramenta("1", "escolher", '{"refeicao":"almoco","posicao":0}'),
            )
        )
    )
    conversa = ConversaPlanejador(ExecutorPlanejador(planejador), modelo)
    acao = conversa.responder("Escolhi").acoes_pendentes[0]
    acao.argumentos["posicao"] = 999
    assert conversa.confirmar(acao.id).dados[0].resultado["posicao"] == 0


def test_poda_preserva_turnos_inteiros_com_ferramentas():
    chamada = RespostaModelo(chamadas=(ChamadaFerramenta("1", "metas", "{}"),))
    modelo = ModeloRoteirizado(
        chamada, RespostaModelo(texto="Metas"), chamada, RespostaModelo(texto="Metas")
    )
    conversa = ConversaPlanejador(ExecutorPlanejador(agente()), modelo, max_turnos=1)
    conversa.responder("Metas")
    conversa.responder("Novamente")
    papeis = [m["role"] for m in modelo.pedidos[-1][0]]
    assert papeis == ["system", "system", "user", "assistant", "tool"]


def test_retorno_excessivo_de_ferramenta_descarta_turno_completo():
    modelo = ModeloRoteirizado(
        RespostaModelo(chamadas=(ChamadaFerramenta("1", "dia", "{}"),)),
        RespostaModelo(texto="Recuperado"),
    )
    conversa = ConversaPlanejador(
        ExecutorPlanejador(agente()), modelo, max_caracteres=5000
    )
    assert conversa.responder("Dia").limite_atingido
    assert conversa.responder("Olá").texto == "Recuperado"
    assert not any(m["role"] == "tool" for m in modelo.pedidos[-1][0])
