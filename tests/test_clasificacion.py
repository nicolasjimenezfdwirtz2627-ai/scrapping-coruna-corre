import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from bs4 import BeautifulSoup

import src.descarga.clasificacion as modulo


class TestClasificacion(unittest.TestCase):

    def setUp(self):

        self.temporal = TemporaryDirectory()
        self.addCleanup(self.temporal.cleanup)

        self.raw = Path(self.temporal.name) / "raw"
        self.raw.mkdir()

        self.csv = (
            Path(self.temporal.name)
            / "interim"
            / "clasificacion_raw.csv"
        )

        red = patch(
            "requests.get",
            side_effect=AssertionError("HTTP no permitido")
        )

        self.peticion = red.start()

        self.addCleanup(red.stop)
        self.addCleanup(self.peticion.assert_not_called)

    def crear_html(
        self,
        cabecera="Nº Pruebas",
        puestos=(1,),
        siguiente=None
    ):
        """Genera una clasificación con datos ficticios."""

        filas = ""

        for puesto in puestos:

            filas += f"""
            <tr>
                <td>{puesto}</td>
                <td>Nome ficticio {puesto}</td>
                <td>Apelido ficticio</td>
                <td>100,00</td>
                <td>7,00</td>
                <td>{puesto}-M</td>
                <td>{puesto}-SNRM</td>
            </tr>
            """

        paginacion = ""

        if siguiente is not None:

            paginacion = f"""
            <ul class="pagination">
                <li>
                    <a href="?page={siguiente}">
                        Siguiente
                    </a>
                </li>
            </ul>
            """

        return f"""
        <table>
            <thead>
                <tr>
                    <th>Puesto</th>
                    <th>Nombre</th>
                    <th>Apellidos</th>
                    <th>Puntos</th>
                    <th>{cabecera}</th>
                    <th>Puesto Sexo</th>
                    <th>Puesto Categoria</th>
                </tr>
            </thead>
            <tbody>
                {filas}
            </tbody>
        </table>
        {paginacion}
        """

    def test_cabecera_numero_pruebas(self):
        """Reconoce la cabecera Nº Pruebas."""

        soup = BeautifulSoup(
            self.crear_html("Nº Pruebas"),
            "html.parser"
        )

        filas = modulo.extraer_filas_oficial(soup)

        self.assertEqual(len(filas), 1)
        self.assertEqual(filas[0]["num_probas"], "7,00")

    def test_cabecera_desempate(self):
        """Reconoce la variante desempate1."""

        soup = BeautifulSoup(
            self.crear_html("desempate1"),
            "html.parser"
        )

        filas = modulo.extraer_filas_oficial(soup)

        self.assertEqual(filas[0]["num_probas"], "7,00")

    def test_equivalencia_cabeceras(self):
        """Las tres variantes producen los mismos datos."""

        resultados = []

        for cabecera in ("desempate1", "Nº Pruebas", "Nº carreras"):

            soup = BeautifulSoup(
                self.crear_html(cabecera),
                "html.parser"
            )

            resultados.append(
                modulo.extraer_filas_oficial(soup)
            )

        self.assertEqual(resultados[0], resultados[1])
        self.assertEqual(resultados[0], resultados[2])

    def test_cabecera_incorrecta(self):
        """Rechaza tablas con columnas desconocidas."""

        soup = BeautifulSoup(
            self.crear_html("Columna desconocida"),
            "html.parser"
        )

        with self.assertRaises(ValueError):
            modulo.extraer_filas_oficial(soup)

    def test_fila_incompleta(self):
        """Detecta filas con columnas ausentes."""

        html = self.crear_html().replace(
            "<td>7,00</td>",
            ""
        )

        soup = BeautifulSoup(html, "html.parser")

        with self.assertRaises(ValueError):
            modulo.extraer_filas_oficial(soup)

    def test_contrato_datos(self):
        """Conserva las columnas y los valores originales."""

        soup = BeautifulSoup(
            self.crear_html(),
            "html.parser"
        )

        fila = modulo.extraer_filas_oficial(soup)[0]

        self.assertEqual(
            list(fila.keys()),
            [
                "puesto", "nome", "apelidos",
                "puntos", "num_probas",
                "p_sexo", "p_categoria"
            ]
        )

        self.assertEqual(fila["puntos"], "100,00")
        self.assertEqual(fila["num_probas"], "7,00")

    def test_descarga_completa_desde_cache(self):
        """Procesa páginas con diferentes cabeceras sin HTTP."""

        (self.raw / "clasificaciones_2026.html").write_text(
            """
            <a href="/es/web/resultado/edicion-63/clasificacion/157">
                Clasificación individual Adultos
            </a>
            """,
            encoding="utf-8"
        )

        (self.raw / "clasificacion_p001.html").write_text(
            self.crear_html(
                cabecera="desempate1",
                puestos=(1, 2),
                siguiente=2
            ),
            encoding="utf-8"
        )

        (self.raw / "clasificacion_p002.html").write_text(
            self.crear_html(
                cabecera="Nº Pruebas",
                puestos=(3,)
            ),
            encoding="utf-8"
        )

        with (
            patch.object(modulo, "RAW_CLASIFICACION", self.raw),
            patch.object(modulo, "CSV_CLASIFICACION", self.csv)
        ):

            df = modulo.descargar_clasificacion_oficial()

        self.assertEqual(len(df), 3)
        self.assertEqual(
            df["puesto"].tolist(),
            ["1", "2", "3"]
        )
        self.assertTrue(self.csv.exists())


if __name__ == "__main__":
    unittest.main()