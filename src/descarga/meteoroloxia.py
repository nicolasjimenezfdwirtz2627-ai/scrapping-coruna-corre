import json
import pandas as pd

from datetime import datetime
from urllib.parse import urlencode

from .config import (
    INTERIM,
    EXTERNAL,
    RAW_METEOROLOXIA,
    URL_METEOGALICIA,
    ID_ESTACION,
    PARAM_TEMPERATURA,
    PARAM_PRECIPITACION,
    NUM_CARREIRAS
)

from .scraper import descargar


COLUMNAS = [
    "orde",
    "fecha",
    "id_estacion",
    "nome_estacion",
    "temperatura_c",
    "precipitacion_mm",
    "validacion_temperatura",
    "validacion_precipitacion"
]

def leer_carreiras():
    """Obtiene las fechas de las carreras del CSV original."""

    archivo = INTERIM / "carreiras_raw.csv"

    if not archivo.exists():
        raise FileNotFoundError(
            "No existe carreiras_raw.csv. "
            "Ejecuta primero la fase de descarga principal."
        )

    df = pd.read_csv(archivo, dtype={"fecha": str})

    if not {"orde", "nome", "fecha"}.issubset(df.columns):
        raise ValueError("El CSV de carreras no tiene las columnas esperadas.")

    if len(df) != NUM_CARREIRAS:
        raise ValueError("Número de carreras incorrecto.")

    if df["orde"].duplicated().any():
        raise ValueError("Se encontraron carreras repetidas.")

    df = df.sort_values("orde")

    print(f"Carreras encontradas: {len(df)}")

    return df


def construir_url(fecha):
    """Construye la URL de consulta para una fecha concreta."""

    parametros = {
        "idEst": ID_ESTACION,
        "idParam": (
            f"{PARAM_TEMPERATURA},{PARAM_PRECIPITACION}"
        ),
        "dataIni": fecha,
        "dataFin": fecha
    }

    return f"{URL_METEOGALICIA}?{urlencode(parametros)}"


def descargar_meteoroloxia_dia(fecha):
    """Descarga o reutiliza los datos meteorológicos de un día."""

    fecha_iso = datetime.strptime(
        fecha, "%d/%m/%Y"
    ).strftime("%Y-%m-%d")

    url = construir_url(fecha)

    destino = RAW_METEOROLOXIA / (
        f"estacion_{ID_ESTACION}_{fecha_iso}.json"
    )

    contenido = descargar(url, destino)

    return json.loads(contenido)


def extraer_medidas(datos, orde, fecha):
    """Extrae las mediciones necesarias según el contrato."""

    fecha_esperada = datetime.strptime(
        fecha, "%d/%m/%Y"
    ).date()

    for dia in datos["listDatosDiarios"]:

        fecha_api = datetime.fromisoformat(dia["data"]).date()

        if fecha_api != fecha_esperada:
            continue

        for estacion in dia["listaEstacions"]:

            if estacion["idEstacion"] != ID_ESTACION:
                continue

            medidas = {
                medida["codigoParametro"]: medida
                for medida in estacion["listaMedidas"]
            }

            temperatura = medidas.get(PARAM_TEMPERATURA, {})
            precipitacion = medidas.get(PARAM_PRECIPITACION, {})

            return {
                "orde": orde,
                "fecha": fecha,
                "id_estacion": estacion["idEstacion"],
                "nome_estacion": estacion["estacion"],
                "temperatura_c": temperatura.get("valor"),
                "precipitacion_mm": precipitacion.get("valor"),
                "validacion_temperatura": temperatura.get(
                    "lnCodigoValidacion"
                ),
                "validacion_precipitacion": precipitacion.get(
                    "lnCodigoValidacion"
                )
            }

    raise ValueError(
        f"No se encontraron datos de la estación "
        f"{ID_ESTACION} para el día {fecha}."
    )


def descargar_meteoroloxia():
    """Genera el CSV meteorológico de las seis carreras."""

    print("\n=== DESCARGA DE METEOROLOGÍA ===")

    carreiras = leer_carreiras()

    resultados = []

    for carreira in carreiras.itertuples(index=False):

        print(f"\nCarrera {carreira.orde}: {carreira.nome}")
        print(f"Fecha: {carreira.fecha}")

        datos = descargar_meteoroloxia_dia(carreira.fecha)

        fila = extraer_medidas(
            datos,
            carreira.orde,
            carreira.fecha
        )

        resultados.append(fila)

        print(f"Temperatura: {fila['temperatura_c']} °C")
        print(f"Precipitación: {fila['precipitacion_mm']} mm")
        print(
            f"Validación temperatura: "
            f"{fila['validacion_temperatura']}"
        )
        print(
            f"Validación precipitación: "
            f"{fila['validacion_precipitacion']}"
        )

    df = pd.DataFrame(resultados, columns=COLUMNAS)

    if len(df) != NUM_CARREIRAS:
        raise ValueError("Número incorrecto de registros meteorológicos.")

    EXTERNAL.mkdir(parents=True, exist_ok=True)

    destino = EXTERNAL / "meteoroloxia_raw.csv"

    df.to_csv(
        destino,
        index=False,
        encoding="utf-8"
    )

    print("\n=== RESUMEN DE METEOROLOGÍA ===")
    print(df.to_string(index=False))

    print(f"\nFilas generadas: {len(df)}")
    print(f"Columnas: {len(df.columns)}")
    print(f"CSV generado: {destino.name}")

    return df


if __name__ == "__main__":
    descargar_meteoroloxia()