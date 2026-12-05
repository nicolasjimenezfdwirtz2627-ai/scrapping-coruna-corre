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


if __name__ == "__main__":
    unittest.main()