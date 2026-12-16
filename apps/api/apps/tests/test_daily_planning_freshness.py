from datetime import date
from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.test import SimpleTestCase

from apps.planning.daily_service import PlanejamentoDiarioService


class DailyPlanningFreshnessTests(SimpleTestCase):
    def test_consulta_e_lista_marcam_dia_com_politicas_legadas_como_desatualizado(self):
        service = PlanejamentoDiarioService()
        day = SimpleNamespace(
            pk='day', data=date(2026, 12, 16), versao=1, perfil_versao=1,
            regiao='Brasil', energia_dia_kcal=2000, metodo_energia='anjos',
            atualizado_em=date(2026, 12, 16),
        )
        payload = {'avisos': [], 'avisos_metas': [], 'refeicoes': {}}
        service._perfis = Mock()
        service._perfis.obter_opcional.return_value = (SimpleNamespace(restricoes_versao=1), {'avaliacao': {}})
        service._dias = Mock()
        service._dias.obter.return_value = (day, payload)
        service._dias.listar_intervalo.return_value = [(day, payload)]
        with patch('apps.planning.policies.versao_politicas', return_value='atual'):
            self.assertTrue(service.consultar_dia(1, data_dia=day.data)['dia']['precisa_revalidacao'])
            self.assertTrue(service.listar_dias(1, inicio=day.data, fim=day.data)['dias'][0]['precisa_revalidacao'])
        service._dias.atualizar.assert_not_called()
