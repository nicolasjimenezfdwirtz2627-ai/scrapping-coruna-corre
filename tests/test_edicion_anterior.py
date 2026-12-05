import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import src.descarga.carreiras as modulo


class TestEdicionAnterior(unittest.TestCase):

    def setUp(self):
        self.temporal = TemporaryDirectory()
        self.addCleanup(self.temporal.cleanup)

        self.raw = Path(self.temporal.name)

        parche = patch.object(modulo, "RAW", self.raw)
        parche.start()
        self.addCleanup(parche.stop)

        red = patch(
            "requests.get",
            side_effect=AssertionError("HTTP no permitido")
        )

        self.peticion = red.start()
        self.addCleanup(red.stop)
        self.addCleanup(self.peticion.assert_not_called)

    def preparar_edicion(self, anio, carpeta):
        """Genera una edición ficticia con siete carreras."""

        carpeta.mkdir(parents=True, exist_ok=True)

        (carpeta / f"edicion_{anio}.html").write_text(
            '<a href="eventos">POR EVENTO</a>',
            encoding="utf-8"
        )

        enlaces = "".join(
            f'<a href="evento-{i}">Carreira {i}</a>'
            for i in range(1, 8)
        )

        (carpeta / f"eventos_{anio}.html").write_text(
            enlaces,
            encoding="utf-8"
        )

        for i in range(1, 8):
            (carpeta / f"carreira_{i:02d}.html").write_text(
                f'<a href="competicion-{100+i}">'
                'ABSOLUTA</a>',
                encoding="utf-8"
            )

    def test_edicion_actual(self):
        """Mantiene el comportamiento original de 2026."""

        self.preparar_edicion(2026, self.raw)

        carreiras = modulo.descubrir_carreiras()
        carreiras = modulo.descubrir_absolutas(carreiras)

        self.assertEqual(len(carreiras), 6)

        self.assertEqual(
            [c["orde"] for c in carreiras],
            list(range(1, 7))
        )

        self.assertTrue(
            all("url_absoluta" in c for c in carreiras)
        )

    def test_edicion_anterior(self):
        """Permite seleccionar siete carreras y otra caché."""

        carpeta = self.raw / "edicion_2025"

        self.preparar_edicion(2025, carpeta)

        carreiras = modulo.descubrir_carreiras(
            url_edicion=(
                "https://example.com/resultado/edicion-58"
            ),
            carpeta_raw=carpeta,
            anio=2025,
            num_carreiras=7
        )

        carreiras = modulo.descubrir_absolutas(
            carreiras,
            carpeta_raw=carpeta
        )

        self.assertEqual(len(carreiras), 7)

        self.assertEqual(
            [c["orde"] for c in carreiras],
            list(range(1, 8))
        )

        self.assertTrue(
            all("url_absoluta" in c for c in carreiras)
        )

        self.assertFalse(
            (self.raw / "carreira_01.html").exists()
        )

    def test_extraer_distancia(self):
        """Distingue la absoluta de otras categorías."""

        from bs4 import BeautifulSoup

        soup = BeautifulSoup("""
            <div>PEQUES | 150 m</div>
            <div>ABSOLUTA (2007 e anteriores) | 6625 m</div>
            <div>ANDAINA | 4980 m</div>
        """, "html.parser")

        self.assertEqual(
            modulo.extraer_distancia(soup),
            6625
        )

    def test_distancia_ausente(self):
        """No inventa distancias que no aparecen."""

        from bs4 import BeautifulSoup

        soup = BeautifulSoup(
            "<div>SUB18 | 2400 m</div>",
            "html.parser"
        )

        with self.assertRaises(ValueError):
            modulo.extraer_distancia(soup)

    def test_distancia_ambigua(self):
        """Detecta distancias absolutas contradictorias."""

        from bs4 import BeautifulSoup

        soup = BeautifulSoup("""
            <div>ABSOLUTA (2007 e anteriores) | 6000 m</div>
            <div>ABSOLUTA (2007 e anteriores) | 7000 m</div>
        """, "html.parser")

        with self.assertRaises(ValueError):
            modulo.extraer_distancia(soup)

    def test_extraer_fecha(self):
        """Conserva el funcionamiento del parser de fechas."""

        from bs4 import BeautifulSoup

        soup = BeautifulSoup("""
            <h3>Lugar y Horarios</h3>
            <p>15 de Marzo de 2025 a las 17:00</p>
        """, "html.parser")

        fecha = modulo.extraer_fecha(soup, 1)

        self.assertEqual(
            fecha.strftime("%d/%m/%Y"),
            "15/03/2025"
        )

    def test_metadatos_desde_cache(self):
        """Extrae fecha y distancia sin peticiones HTTP."""

        from src.descarga.edicion_anterior import (
            extraer_metadatos_edicion
        )

        carpeta = self.raw / "edicion_2025"
        carpeta.mkdir()

        (carpeta / "carreira_01_info.html").write_text("""
            <h3>Lugar y Horarios</h3>
            <p>15 de Marzo de 2025 a las 17:00</p>
            <div>ABSOLUTA (2007 e anteriores) | 6625 m</div>
        """, encoding="utf-8")

        carreiras = [{
            "orde": 1,
            "nome": "Carreira de proba",
            "url": "https://example.com/resultado/evento-1"
        }]

        df = extraer_metadatos_edicion(
            carreiras,
            carpeta,
            2025
        )

        self.assertEqual(len(df), 1)
        self.assertEqual(df.iloc[0]["distancia_m"], 6625)
        self.assertEqual(df.iloc[0]["fecha"], "15/03/2025")


    def test_descarga_historica_completa(self):
        """Genera siete CSV históricos sin acceder a la web."""

        import src.descarga.edicion_anterior as historico

        carpeta = self.raw / "edicion_2025"
        salida = self.raw / "interim_2025"

        self.preparar_edicion(2025, carpeta)

        html = """
        <table>
            <thead>
                <tr>
                    <th>Puesto</th>
                    <th>Dorsal</th>
                    <th>Nombre</th>
                    <th>Apellidos</th>
                    <th>P. Sexo</th>
                    <th>P. Categoría</th>
                    <th>Tiempo</th>
                </tr>
            </thead>
            <tbody>
                <tr>
                    <td>1</td>
                    <td>100</td>
                    <td>Nome ficticio</td>
                    <td>Apelido ficticio</td>
                    <td>1-M</td>
                    <td>1-SNRM</td>
                    <td>00:25:00</td>
                </tr>
            </tbody>
        </table>
        """

        for i in range(1, 8):
            archivo = carpeta / (
                f"carreira_{i:02d}_resultados_p001.html"
            )
            archivo.write_text(html, encoding="utf-8")

        with patch.object(historico, "RAW_2025", carpeta):
            with patch.object(historico, "INTERIM_2025", salida):

                carreiras = historico.descubrir_edicion_anterior()

                resumen = historico.descargar_resultados_2025(
                    carreiras
                )

        self.assertEqual(len(resumen), 7)
        self.assertEqual(resumen["participacions"].sum(), 7)

        self.assertEqual(
            len(list(salida.glob("*_raw.csv"))),
            7
        )


if __name__ == "__main__":
    unittest.main()