import re

from urllib.parse import urljoin, urlparse

from .config import RAW, INTERIM
from .scraper import obtener_soup
from .carreiras import descargar_clasificacion


# Configuración de San Silvestre (O2)
ANIO_SAN_SILVESTRE = 2025

URL_SAN_SILVESTRE = (
    "https://sansilvestrecoruna.com/es/web/resultado/"
)

RAW_SAN_SILVESTRE = RAW / "san_silvestre"

CSV_SAN_SILVESTRE = INTERIM / "san_silvestre_raw.csv"

COLUMNAS = [
    "puesto",
    "dorsal",
    "nome",
    "apelidos",
    "p_sexo",
    "p_categoria",
    "tempo"
]


def descubrir_edicion():
    """Localiza automáticamente el evento del año seleccionado."""

    soup = obtener_soup(
        URL_SAN_SILVESTRE,
        RAW_SAN_SILVESTRE / "historico.html"
    )

    candidatas = {}

    for enlace in soup.find_all("a", href=True):

        texto = enlace.get_text(" ", strip=True)

        url = urljoin(
            URL_SAN_SILVESTRE,
            enlace["href"]
        )

        ruta = urlparse(url).path

        if not re.search(r"/evento-\d+/?$", ruta):
            continue

        if not re.search(
            rf"\b{ANIO_SAN_SILVESTRE}\b",
            texto
        ):
            continue

        candidatas[url] = texto

    if len(candidatas) != 1:
        raise ValueError(
            f"Se esperaba una edición de "
            f"{ANIO_SAN_SILVESTRE}, "
            f"pero se encontraron {len(candidatas)}."
        )

    url_evento, nome = next(iter(candidatas.items()))

    print("\n=== EDICIÓN DE SAN SILVESTRE ===")
    print(f"[OK] Evento: {nome}")
    print(f"[OK] URL: {url_evento}")

    return url_evento


def descubrir_carrera_principal(url_evento):
    """Localiza la competición principal de San Silvestre."""

    soup = obtener_soup(
        url_evento,
        RAW_SAN_SILVESTRE / (
            f"evento_{ANIO_SAN_SILVESTRE}.html"
        )
    )

    candidatas = {}

    for enlace in soup.find_all("a", href=True):

        texto = enlace.get_text(" ", strip=True)

        if not texto.upper().startswith("CARRERA PRINCIPAL"):
            continue

        url = urljoin(
            url_evento,
            enlace["href"]
        )

        ruta = urlparse(url).path

        if re.search(r"/competicion-\d+/?$", ruta):
            candidatas[url] = texto

    if len(candidatas) != 1:
        raise ValueError(
            "No se pudo identificar una única "
            "carrera principal."
        )

    url_competicion, nome = next(iter(candidatas.items()))

    print("\n=== CARRERA PRINCIPAL ===")
    print(f"[OK] Competición: {nome}")
    print(f"[OK] URL: {url_competicion}")

    return url_competicion


def descargar_san_silvestre():
    """Descarga la clasificación principal de San Silvestre."""

    print("\n=== DESCARGA DE SAN SILVESTRE ===")

    url_evento = descubrir_edicion()

    url_competicion = descubrir_carrera_principal(
        url_evento
    )

    df = descargar_clasificacion(
        url=url_competicion,
        carpeta_raw=RAW_SAN_SILVESTRE,
        prefijo="resultados",
        destino_csv=CSV_SAN_SILVESTRE
    )

    # Comprobar el contrato de datos
    if df.columns.tolist() != COLUMNAS:
        raise ValueError(
            "El CSV no cumple el contrato de datos."
        )

    if df.empty:
        raise ValueError(
            "No se han obtenido resultados."
        )

    print("\n=== RESUMEN DE SAN SILVESTRE ===")
    print(f"Edición: {ANIO_SAN_SILVESTRE}")
    print(f"Total de resultados: {len(df)}")
    print(f"Columnas: {len(df.columns)}")
    print(f"Filas duplicadas: {df.duplicated().sum()}")
    print(f"CSV generado: {CSV_SAN_SILVESTRE.name}")

    return df


if __name__ == "__main__":
    descargar_san_silvestre()