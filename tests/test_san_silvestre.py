import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pandas as pd
import src.descarga.san_silvestre as modulo


class TestSanSilvestre(unittest.TestCase):

    def setUp(self):
        """Prepara un entorno aislado con HTML ficticios."""

        self.temporal = TemporaryDirectory()
        self.addCleanup(self.temporal.cleanup)

        raiz = Path(self.temporal.name)

        self.raw = raiz / "raw"
        self.raw.mkdir()

        self.csv = raiz / "interim" / "san_silvestre_raw.csv"

        # Sustituir temporalmente las rutas reales
        for nombre, valor in (
            ("RAW_SAN_SILVESTRE", self.raw),
            ("CSV_SAN_SILVESTRE", self.csv),
        ):
            parche = patch.object(modulo, nombre, valor)
            parche.start()
            self.addCleanup(parche.stop)

        # Bloquear cualquier petición HTTP
        red = patch(
            "requests.get",
            side_effect=AssertionError("HTTP no permitido")
        )

        self.peticion = red.start()

        self.addCleanup(red.stop)
        self.addCleanup(self.peticion.assert_not_called)

        self.url_evento = (
            modulo.URL_SAN_SILVESTRE + "evento-101"
        )

        self.url_competicion = (
            modulo.URL_SAN_SILVESTRE + "competicion-201"
        )

        self.guardar("historico.html", '''
            <a href="evento-100">SAN SILVESTRE 2024</a>
            <a href="evento-101">SAN SILVESTRE 2025</a>
        ''')

        self.guardar("evento_2025.html", '''
            <a href="competicion-201">CARRERA PRINCIPAL (Absoluta y Andaina)</a>
            <a href="competicion-202">MARCHA NÓRDICA</a>
        ''')

    def guardar(self, nombre, contenido):
        """Almacena un HTML ficticio en la caché temporal."""

        (self.raw / nombre).write_text(
            contenido,
            encoding="utf-8"
        )

    def pagina(self, puestos, siguiente=False):
        """Genera una tabla de resultados ficticios."""

        filas = "".join(
            f"<tr><td></td><td>{p}</td><td>{100+p}</td>"
            f"<td>PERSOA {p}</td><td>EXEMPLO</td>"
            f"<td>M-{p}</td><td>SNM-{p}</td>"
            f"<td>00:25:00</td></tr>"
            for p in puestos
        )

        enlace = (
            '<ul class="pagination"><li>'
            '<a href="?page=2">Siguiente</a></li></ul>'
            if siguiente else ""
        )

        return f'''
            <meta charset="utf-8">
            <table>
                <thead>
                    <tr>
                        <th></th>
                        <th>Puesto</th>
                        <th>Dorsal</th>
                        <th>Nombre</th>
                        <th>Apellidos</th>
                        <th>P. Sexo</th>
                        <th>P. Categoría</th>
                        <th>Tiempo</th>
                    </tr>
                </thead>
                <tbody>{filas}</tbody>
            </table>
            {enlace}
        '''

    def test_descubrir_edicion(self):
        """Selecciona la edición correcta."""

        self.assertEqual(
            modulo.descubrir_edicion(),
            self.url_evento
        )

    def test_descubrir_carrera_principal(self):
        """Selecciona la carrera principal."""

        self.assertEqual(
            modulo.descubrir_carrera_principal(
                self.url_evento
            ),
            self.url_competicion
        )

    def test_edicion_ausente(self):
        """Detecta que no existe la edición solicitada."""

        self.guardar(
            "historico.html",
            '<a href="evento-100">2024</a>'
        )

        with self.assertRaises(ValueError):
            modulo.descubrir_edicion()

    def test_competicion_ambigua(self):
        """Detecta varias competiciones candidatas."""

        self.guardar("evento_2025.html", '''
            <a href="competicion-201">CARRERA PRINCIPAL A</a>
            <a href="competicion-202">CARRERA PRINCIPAL B</a>
        ''')

        with self.assertRaises(ValueError):
            modulo.descubrir_carrera_principal(
                self.url_evento
            )

    def test_descarga_completa_desde_cache(self):
        """Comprueba el pipeline completo con datos ficticios."""

        self.guardar(
            "resultados_p001.html",
            self.pagina([1, 2], True)
        )

        self.guardar(
            "resultados_p002.html",
            self.pagina([3])
        )

        df = modulo.descargar_san_silvestre()

        self.assertEqual(df.shape, (3, 7))

        self.assertEqual(
            df.columns.tolist(),
            modulo.COLUMNAS
        )

        self.assertTrue(self.csv.exists())

        guardado = pd.read_csv(
            self.csv,
            dtype=str,
            keep_default_na=False
        )

        pd.testing.assert_frame_equal(df, guardado)

        # Comprobar la reproducibilidad
        original = self.csv.read_bytes()

        modulo.descargar_san_silvestre()

        self.assertEqual(
            self.csv.read_bytes(),
            original
        )

    def test_pagina_repetida(self):
        """Detecta páginas con resultados idénticos."""

        self.guardar(
            "resultados_p001.html",
            self.pagina([1, 2], True)
        )

        self.guardar(
            "resultados_p002.html",
            self.pagina([1, 2])
        )

        with self.assertRaisesRegex(
            ValueError,
            "páginas repetidas"
        ):
            modulo.descargar_san_silvestre()

        self.assertFalse(self.csv.exists())


if __name__ == "__main__":
    unittest.main()