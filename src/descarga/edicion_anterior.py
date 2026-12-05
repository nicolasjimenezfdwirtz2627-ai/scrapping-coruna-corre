from .config import RAW, INTERIM

from .carreiras import (
    descubrir_carreiras,
    descubrir_absolutas
)


# Configuración de la edición anterior (O3)
ANIO_2025 = 2025

URL_EDICION_2025 = (
    "https://corunacorre.com/es/web/resultado/edicion-58"
)

NUM_CARREIRAS_2025 = 7

RAW_2025 = RAW / "edicion_2025"

INTERIM_2025 = INTERIM / "edicion_2025"

CSV_DISTANCIAS_2026 = INTERIM / "distancias_2026_raw.csv"


def descubrir_edicion_anterior():
    """Localiza las carreras absolutas de la edición de 2025."""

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


if __name__ == "__main__":
    descubrir_edicion_anterior()