"""Testes automatizados do AquaAlerta. Executar: python -m unittest discover src"""

import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

import analise
import banco
import gerar_dados
import modelo


class TestAquaAlerta(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.csv = gerar_dados.salvar_csv(
            gerar_dados.gerar_leituras(gerar_dados.gerar_residencias()), cls.tmp / "t.csv")
        df, _ = analise.carregar_dados(cls.csv)
        cls.df = analise.criar_variaveis(df)

    def test_base_tem_tamanho_esperado(self):
        self.assertEqual(len(self.df), gerar_dados.N_RESIDENCIAS * gerar_dados.N_DIAS)

    def test_geracao_reprodutivel(self):
        a = gerar_dados.gerar_leituras(gerar_dados.gerar_residencias())
        b = gerar_dados.gerar_leituras(gerar_dados.gerar_residencias())
        self.assertEqual(a, b)

    def test_limpeza_remove_invalidos(self):
        sujo = pd.DataFrame({
            "residencia_id": [1, 1, 2, 3], "bairro": ["A"] * 4, "moradores": [2, 2, 0, 3],
            "data": ["2026-08-01", "2026-08-01", "2026-08-01", "2026-08-01"],
            "consumo_litros": [300, 300, 200, -5], "consumo_madrugada_litros": [2, 2, 1, 1],
            "vazamento": [0, 0, 0, 0]})
        caminho = self.tmp / "sujo.csv"
        sujo.to_csv(caminho, index=False)
        limpo, removidos = analise.carregar_dados(caminho)
        self.assertEqual(len(limpo), 1)   # duplicada, 0 moradores e consumo negativo saem
        self.assertEqual(removidos, 3)

    def test_classificar_faixa(self):
        self.assertEqual(analise.classificar_faixa(100), "Adequado (<=110)")
        self.assertEqual(analise.classificar_faixa(150), "Moderado (110-180)")
        self.assertEqual(analise.classificar_faixa(250), "Alto (>180)")

    def test_vazamento_aumenta_madrugada(self):
        g = self.df.groupby("vazamento")["consumo_madrugada_litros"].mean()
        self.assertGreater(g[1], g[0] * 3)

    def test_modelo_supera_minimo(self):
        treino, teste = modelo.separar_por_residencia(self.df)
        self.assertTrue(set(treino.residencia_id).isdisjoint(set(teste.residencia_id)))
        arvore = modelo.treinar(treino)
        m = modelo.avaliar(teste["vazamento"], arvore.predict(teste[modelo.FEATURES]))
        self.assertGreater(m["recall"], 0.7)
        self.assertGreater(m["precisao"], 0.7)

    def test_banco_importa_e_consulta(self):
        con = banco.conectar(self.tmp / "t.db")
        n = banco.importar_csv(con, self.csv)
        banco.importar_csv(con, self.csv)  # reimportar não duplica
        total = con.execute("SELECT COUNT(*) FROM leituras").fetchone()[0]
        self.assertEqual(n, total)
        self.assertEqual(len(banco.consumo_por_bairro(con)), 4)
        con.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
