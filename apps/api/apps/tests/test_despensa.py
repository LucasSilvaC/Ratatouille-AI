from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from django.core.management import call_command
from django.test import TestCase

from ..foods.despensa import carregar_despensa
from ..models import Alimento, AlimentoClassificacao, AlimentoNutriente, Classe, DespensaPlanejador, Nutriente


ALERGENOS = (
    "alergeno_gluten", "alergeno_leite", "alergeno_ovos", "alergeno_peixes",
    "alergeno_crustaceos", "alergeno_amendoim", "alergeno_soja", "alergeno_castanhas_nozes",
)


class DespensaTest(TestCase):
    def test_micronutrientes_disponiveis_sao_transmitidos_sem_exigir_os_ausentes(self):
        classe = Classe.objects.create(nome="Teste micronutrientes")
        alimento = Alimento.objects.create(pk="MICRO1", descricao="Alimento", classe=classe)
        classificacao = AlimentoClassificacao.objects.create(
            alimento=alimento, nova=1, grupo_tbca="teste", marcacoes=dict.fromkeys(ALERGENOS, 0),
        )
        DespensaPlanejador.objects.create(
            alimento=classificacao, regiao="Brasil", refeicao="almoco", grupo="proteina",
            camada="nucleo", vezes=10, porcao_g=100, rank=1,
        )
        for nome, unidade, valor in (
            ("Energia", "kcal", 100), ("Proteína", "g", 15), ("Carboidrato total", "g", 1),
            ("Lipídios", "g", 3), ("Fibra alimentar", "g", 2), ("Sódio", "mg", 40),
            ("Ferro", "mg", 3.2),
        ):
            nutriente = Nutriente.objects.create(componente=nome, unidade=unidade)
            AlimentoNutriente.objects.create(alimento=alimento, nutriente=nutriente, valor_numerico=valor)
        linha, = carregar_despensa()
        self.assertEqual(linha["ferro_mg"], 3.2)
        self.assertEqual(linha["vit_b12_mcg"], 0.0)

    def test_importacao_preserva_alimento_existe_e_pode_ser_repetida(self):
        classe = Classe.objects.create(nome="Teste")
        alimento = Alimento.objects.create(pk="C0716F", descricao="Descrição da API", classe=classe)
        for nome, unidade in (
            ("Energia", "kcal"), ("Proteína", "g"), ("Carboidrato total", "g"),
            ("Lipídios", "g"), ("Fibra alimentar", "g"), ("Sódio", "mg"),
        ):
            nutriente = Nutriente.objects.create(componente=nome, unidade=unidade)
            AlimentoNutriente.objects.create(alimento=alimento, nutriente=nutriente, valor_numerico=15)
        with TemporaryDirectory() as pasta:
            arquivo = Path(pasta) / "despensa.csv"
            arquivo.write_text(
                "codigo,regiao,refeicao,grupo,camada,vezes,porcao_g,rank,grupo_tbca,nova,nutriscore,id_base,"
                + ",".join(ALERGENOS) + "\n"
                + "C0716F,Sudeste,almoco,proteina,nucleo,10,100,1,aves,1,A,frango|ave,0,0,0,0,0,0,1,0\n",
                encoding="utf-8",
            )
            for _ in range(2):
                call_command("importar_despensa", arquivo, stdout=StringIO())

        self.assertEqual(AlimentoClassificacao.objects.count(), 1)
        self.assertEqual(DespensaPlanejador.objects.count(), 1)
        alimento.refresh_from_db()
        self.assertEqual(alimento.descricao, "Descrição da API")
        self.assertEqual(AlimentoClassificacao.objects.get().marcacoes["alergeno_leite"], 0)
        for codigo, marcacoes in (
            ("NULL01", {**dict.fromkeys(ALERGENOS, 0), "alergeno_leite": None}),
            ("MISS01", {"alergeno_leite": 0}),
        ):
            candidato = Alimento.objects.create(pk=codigo, descricao="Sem dados completos", classe=classe)
            classificacao = AlimentoClassificacao.objects.create(
                alimento=candidato, nova=1, grupo_tbca="aves", marcacoes=marcacoes,
            )
            DespensaPlanejador.objects.create(
                alimento=classificacao, regiao="Sudeste", refeicao="almoco", grupo="proteina",
                camada="nucleo", vezes=10, porcao_g=100, rank=2,
            )
        with self.assertNumQueries(2):
            linha, = carregar_despensa()
        self.assertEqual(linha["descricao"], "Descrição da API")
        self.assertEqual(linha["energia_kcal"], 15)
        self.assertEqual(linha["id_base"], "frango|ave")
        self.assertEqual(linha["alergeno_soja"], 1)
