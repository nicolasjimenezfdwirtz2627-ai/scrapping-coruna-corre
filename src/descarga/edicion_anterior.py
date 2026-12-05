import pandas as pd

from .config import RAW, INTERIM

from .carreiras import (
    descubrir_carreiras,
    descubrir_absolutas,
    obtener_info_carreira,
    extraer_fecha,
    extraer_distancia,
    descargar_clasificacion
)


# Configuración de la edición anterior (O3)
ANIO_2025 = 2025

URL_EDICION_2025 = (
    "https://corunacorre.com/es/web/resultado/edicion-58"
)

NUM_CARREIRAS_2025 = 7

RAW_2025 = RAW / "edicion_2025"

INTERIM_2025 = INTERIM / "edicion_2025"

CSV_METADATOS_2025 = INTERIM_2025 / "carreiras_raw.csv"

CSV_DISTANCIAS_2026 = INTERIM / "distancias_2026_raw.csv"


def descubrir_edicion_anterior():
    """Localiza las carreras absolutas de 2025."""

    print("\n=== EDICIÓN ANTERIOR: 2025 ===")

    carreiras = descubrir_carreiras(
        url_edicion=URL_EDICION_2025,
        carpeta_raw=RAW_2025,
        anio=ANIO_2025,
        num_carreiras=NUM_CARREIRAS_2025
    )

    carreiras = descubrir_absolutas(
        carreiras,
        carpeta_raw=RAW_2025
    )

    if len(carreiras) != NUM_CARREIRAS_2025:
        raise ValueError(
            "Número incorrecto de carreras históricas."
        )

    print("\n=== RESUMEN DE LA EDICIÓN 2025 ===")

    for carreira in carreiras:
        print(
            f"{carreira['orde']}. {carreira['nome']}"
        )
        print(f"   Categoría: {carreira['categoria']}")
        print(f"   URL: {carreira['url_absoluta']}")

    print(f"\nCarreras localizadas: {len(carreiras)}")

    return carreiras


def extraer_metadatos_edicion(carreiras, carpeta_raw, anio):
    """Extrae fechas y distancias de una edición."""

    resultados = []
    fechas = []

    for carreira in carreiras:

        soup = obtener_info_carreira(
            carreira,
            carpeta_raw
        )

        fecha = extraer_fecha(soup, carreira["orde"])
        distancia = extraer_distancia(soup)

        if fecha.year != anio:
            raise ValueError(
                f"Fecha incorrecta para la edición {anio}."
            )

        fechas.append(fecha)

        resultados.append({
            "orde": carreira["orde"],
            "nome": carreira["nome"],
            "fecha": fecha.strftime("%d/%m/%Y"),
            "distancia_m": distancia
        })

        print(
            f"[OK] Carrera {carreira['orde']}: "
            f"{fecha.strftime('%d/%m/%Y')} | "
            f"{distancia} m"
        )

    if fechas != sorted(fechas):
        raise ValueError("Orden cronológico incorrecto.")

    if len(set(fechas)) != len(fechas):
        raise ValueError("Fechas repetidas.")

    df = pd.DataFrame(
        resultados,
        columns=["orde", "nome", "fecha", "distancia_m"]
    )

    if df["orde"].tolist() != list(range(1, len(df) + 1)):
        raise ValueError("Orden de carreras incorrecto.")

    return df


def descargar_metadatos_2025(carreiras):
    """Genera los metadatos completos de 2025."""

    print("\n=== METADATOS DE 2025 ===")

    df = extraer_metadatos_edicion(
        carreiras,
        RAW_2025,
        ANIO_2025
    )

    if len(df) != NUM_CARREIRAS_2025:
        raise ValueError("Metadatos históricos incompletos.")

    CSV_METADATOS_2025.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    df.to_csv(
        CSV_METADATOS_2025,
        index=False,
        encoding="utf-8"
    )

    print(df.to_string(index=False))
    print(f"CSV generado: {CSV_METADATOS_2025.name}")

    return df


def descargar_distancias_2026():
    """Genera las distancias de las seis carreras de 2026."""

    print("\n=== DISTANCIAS DE 2026 ===")

    carreiras = descubrir_carreiras()

    df = extraer_metadatos_edicion(
        carreiras,
        RAW,
        2026
    )

    # Respetar el contrato de datos acordado
    df = df[["orde", "distancia_m"]].copy()

    if len(df) != 6:
        raise ValueError("Distancias de 2026 incompletas.")

    CSV_DISTANCIAS_2026.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    df.to_csv(
        CSV_DISTANCIAS_2026,
        index=False,
        encoding="utf-8"
    )

    print(df.to_string(index=False))
    print(f"CSV generado: {CSV_DISTANCIAS_2026.name}")

    return df


def descargar_resultados_2025(carreiras):
    """Descarga las siete clasificaciones absolutas de 2025."""

    print("\n=== RESULTADOS HISTÓRICOS DE 2025 ===")

    if len(carreiras) != NUM_CARREIRAS_2025:
        raise ValueError("Número incorrecto de carreras.")

    if [c["orde"] for c in carreiras] != list(
        range(1, NUM_CARREIRAS_2025 + 1)
    ):
        raise ValueError("Orden de carreras incorrecto.")

    resumen = []

    for carreira in carreiras:

        orde = carreira["orde"]

        print(f"\n=== CARRERA HISTÓRICA {orde} ===")
        print(carreira["nome"])

        df = descargar_clasificacion(
            url=carreira["url_absoluta"],
            carpeta_raw=RAW_2025,
            prefijo=f"carreira_{orde:02d}_resultados",
            destino_csv=(
                INTERIM_2025 / f"carreira_{orde:02d}_raw.csv"
            )
        )

        resumen.append({
            "orde": orde,
            "nome": carreira["nome"],
            "participacions": len(df)
        })

    df_resumen = pd.DataFrame(resumen)

    print("\n=== RESUMEN GLOBAL DE 2025 ===")
    print(df_resumen.to_string(index=False))

    print(f"\nCarreras procesadas: {len(df_resumen)}")
    print(
        "Participaciones totales:",
        df_resumen["participacions"].sum()
    )

    return df_resumen


if __name__ == "__main__":

    carreiras = descubrir_edicion_anterior()

    descargar_metadatos_2025(carreiras)

    descargar_distancias_2026()

    descargar_resultados_2025(carreiras)