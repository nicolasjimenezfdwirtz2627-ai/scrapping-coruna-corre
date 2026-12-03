import json
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.parse import urlparse, parse_qs

import pandas as pd

from src.descarga.meteoroloxia import (
    construir_url,
    leer_carreiras,
    extraer_medidas,
    descargar_meteoroloxia_dia
)

from src.descarga.config import (
    ID_ESTACION,
    PARAM_TEMPERATURA,
    PARAM_PRECIPITACION
)


class TestMeteoroloxia(unittest.TestCase):

    def setUp(self):
        """Prepara datos meteorológicos ficticios."""

        self.fecha = "14/03/2026"

        self.datos = {
            "listDatosDiarios": [
                {
                    "data": "2026-03-14T00:00:00",
                    "listaEstacions": [
                        {
                            "idEstacion": ID_ESTACION,
                            "estacion": "Estacion ficticia",
                            "listaMedidas": [
                                {
                                    "codigoParametro":
                                        PARAM_PRECIPITACION,
                                    "lnCodigoValidacion": 1,
                                    "unidade": "L/m2",
                                    "valor": 3.5
                                },
                                {
                                    "codigoParametro":
                                        PARAM_TEMPERATURA,
                                    "lnCodigoValidacion": 1,
                                    "unidade": "ºC",
                                    "valor": 15.2
                                }
                            ]
                        }
                    ]
                }
            ]
        }

    def test_construir_url(self):
        """Comprueba los parámetros de la petición."""

        url = construir_url(self.fecha)

        parametros = parse_qs(urlparse(url).query)

        self.assertEqual(
            parametros["idEst"],
            [str(ID_ESTACION)]
        )

        self.assertEqual(
            parametros["dataIni"],
            [self.fecha]
        )

        self.assertEqual(
            parametros["dataFin"],
            [self.fecha]
        )

        self.assertEqual(
            parametros["idParam"],
            [f"{PARAM_TEMPERATURA},{PARAM_PRECIPITACION}"]
        )

    def test_leer_carreiras(self):
        """Comprueba la lectura y ordenación de carreras."""

        df = pd.DataFrame({
            "orde": [6, 5, 4, 3, 2, 1],
            "nome": ["Carrera ficticia"] * 6,
            "fecha": ["14/03/2026"] * 6
        })

        with TemporaryDirectory() as carpeta:

            ruta = Path(carpeta)

            df.to_csv(
                ruta / "carreiras_raw.csv",
                index=False
            )

            with patch(
                "src.descarga.meteoroloxia.INTERIM",
                ruta
            ):
                resultado = leer_carreiras()

                self.assertEqual(
                    resultado["orde"].tolist(),
                    [1, 2, 3, 4, 5, 6]
                )

    def test_carreiras_repetidas(self):
        """Detecta carreras con el mismo orden."""

        df = pd.DataFrame({
            "orde": [1, 1, 3, 4, 5, 6],
            "nome": ["Carrera ficticia"] * 6,
            "fecha": ["14/03/2026"] * 6
        })

        with TemporaryDirectory() as carpeta:

            ruta = Path(carpeta)

            df.to_csv(
                ruta / "carreiras_raw.csv",
                index=False
            )

            with patch(
                "src.descarga.meteoroloxia.INTERIM",
                ruta
            ):
                with self.assertRaises(ValueError):
                    leer_carreiras()

    def test_extraer_medidas(self):
        """Comprueba el contrato de datos completo."""

        resultado = extraer_medidas(
            self.datos,
            1,
            self.fecha
        )

        self.assertEqual(resultado, {
            "orde": 1,
            "fecha": self.fecha,
            "id_estacion": ID_ESTACION,
            "nome_estacion": "Estacion ficticia",
            "temperatura_c": 15.2,
            "precipitacion_mm": 3.5,
            "validacion_temperatura": 1,
            "validacion_precipitacion": 1
        })

    def test_medida_ausente(self):
        """Comprueba que no se inventan mediciones."""

        medidas = (
            self.datos["listDatosDiarios"][0]
            ["listaEstacions"][0]["listaMedidas"]
        )

        # Eliminar la medición de precipitación
        medidas.pop(0)

        resultado = extraer_medidas(
            self.datos,
            1,
            self.fecha
        )

        self.assertIsNone(
            resultado["precipitacion_mm"]
        )

        self.assertIsNone(
            resultado["validacion_precipitacion"]
        )

        self.assertEqual(
            resultado["temperatura_c"],
            15.2
        )

    def test_fecha_incorrecta(self):
        """Detecta datos correspondientes a otra fecha."""

        with self.assertRaises(ValueError):

            extraer_medidas(
                self.datos,
                1,
                "15/03/2026"
            )

    def test_estacion_incorrecta(self):
        """Detecta datos de una estación diferente."""

        self.datos["listDatosDiarios"][0][
            "listaEstacions"
        ][0]["idEstacion"] = 99999

        with self.assertRaises(ValueError):

            extraer_medidas(
                self.datos,
                1,
                self.fecha
            )

    def test_descargar_meteoroloxia_dia(self):
        """Comprueba la descarga e interpretación del JSON."""

        contenido = json.dumps(
            self.datos
        ).encode("utf-8")

        with patch(
            "src.descarga.meteoroloxia.descargar",
            return_value=contenido
        ) as descarga:

            resultado = descargar_meteoroloxia_dia(
                self.fecha
            )

            self.assertEqual(
                resultado,
                self.datos
            )

            descarga.assert_called_once()

            destino = descarga.call_args.args[1]

            self.assertEqual(
                destino.name,
                f"estacion_{ID_ESTACION}_2026-03-14.json"
            )


if __name__ == "__main__":
    unittest.main()