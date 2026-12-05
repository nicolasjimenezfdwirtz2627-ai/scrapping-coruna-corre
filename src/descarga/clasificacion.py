import re

from urllib.parse import urljoin, urlparse

from .config import RAW, INTERIM, URL_EDICION

from .carreiras import (
    descubrir_carreiras,
    descubrir_absolutas,
    descargar_clasificacion
)

from .edicion_anterior import extraer_metadatos_edicion

from .scraper import obtener_soup


# Configuración de la clasificación oficial (O4)
ANIO = 2026
NUM_CARREIRAS_O4 = 7

RAW_CLASIFICACION = RAW / "clasificacion"

INTERIM_CLASIFICACION = INTERIM / "clasificacion"

URL_CLASIFICACIONES = URL_EDICION + "/clasificaciones"

CSV_CLASIFICACION = (
    INTERIM_CLASIFICACION / "clasificacion_raw.csv"
)

CSV_NOVO_MESOIRO = (
    INTERIM_CLASIFICACION / "carreira_07_raw.csv"
)

CSV_METADATOS = (
    INTERIM_CLASIFICACION / "carreiras_raw.csv"
)


def descubrir_carreiras_o4():
    """Localiza las siete carreras de 2026."""

    carreiras = descubrir_carreiras(
        num_carreiras=NUM_CARREIRAS_O4
    )

    if len(carreiras) != NUM_CARREIRAS_O4:
        raise ValueError("Número incorrecto de carreras.")

    if "NOVO MESOIRO" not in carreiras[-1]["nome"].upper():
        raise ValueError(
            "La última carrera no es Novo Mesoiro."
        )

    return carreiras


def descargar_metadatos_o4(carreiras):
    """Genera los metadatos de las siete carreras."""

    print("\n=== METADATOS COMPLETOS DE 2026 ===")

    df = extraer_metadatos_edicion(
        carreiras,
        RAW,
        ANIO
    )

    if len(df) != NUM_CARREIRAS_O4:
        raise ValueError("Metadatos incompletos.")

    CSV_METADATOS.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    df.to_csv(
        CSV_METADATOS,
        index=False,
        encoding="utf-8"
    )

    print(df.to_string(index=False))
    print(f"CSV generado: {CSV_METADATOS.name}")

    return df


def descargar_novo_mesoiro(carreiras):
    """Descarga la clasificación absoluta de Novo Mesoiro."""

    print("\n=== NOVO MESOIRO 2026 ===")

    resultados = descubrir_absolutas(
        [carreiras[-1]],
        carpeta_raw=RAW_CLASIFICACION
    )

    carreira = resultados[0]

    df = descargar_clasificacion(
        url=carreira["url_absoluta"],
        carpeta_raw=RAW_CLASIFICACION,
        prefijo="carreira_07_resultados",
        destino_csv=CSV_NOVO_MESOIRO
    )

    return df


def descubrir_clasificacion_oficial():
    """Localiza la clasificación individual oficial."""

    soup = obtener_soup(
        URL_CLASIFICACIONES,
        RAW_CLASIFICACION / "clasificaciones_2026.html"
    )

    candidatas = set()

    for enlace in soup.find_all("a", href=True):

        texto = enlace.get_text(
            " ", strip=True
        ).casefold()

        if texto != "clasificación individual adultos":
            continue

        url = urljoin(
            URL_CLASIFICACIONES,
            enlace["href"]
        )

        ruta = urlparse(url).path

        if (
            urlparse(url).netloc
            == urlparse(URL_EDICION).netloc
            and re.search(r"/clasificacion/\d+/?$", ruta)
        ):
            candidatas.add(url)

    if len(candidatas) != 1:
        raise ValueError(
            "No se encontró una clasificación "
            "individual inequívoca."
        )

    url = candidatas.pop()

    print("\n=== CLASIFICACIÓN OFICIAL ===")
    print(f"[OK] URL: {url}")

    return url


def extraer_filas_oficial(soup):
    """Extrae las filas de la clasificación oficial del circuito."""

    columnas = {
        "Puesto": "puesto",
        "Nombre": "nome",
        "Apellidos": "apelidos",
        "Puntos": "puntos",
        "Nº Pruebas": "num_probas",
        "Puesto Sexo": "p_sexo",
        "Puesto Categoria": "p_categoria"
    }

    # Equivalencias de cabeceras utilizadas por la web
    equivalencias = {
        "desempate1": "Nº Pruebas",
        "Nº carreras": "Nº Pruebas",
    }

    # Localizar la tabla mediante sus cabeceras
    for tabla in soup.find_all("table"):

        cabeceras = [
            th.get_text(" ", strip=True)
            for th in tabla.select("thead th")
        ]

        # Normalizar las diferentes variantes
        cabeceras = [
            equivalencias.get(cabecera, cabecera)
            for cabecera in cabeceras
        ]

        if all(
            cabeceras.count(columna) == 1
            for columna in columnas
        ):
            break

    else:
        raise ValueError(
            "No se encontró la tabla de clasificación oficial."
        )

    # Relacionar las columnas con sus posiciones
    posiciones = {
        destino: cabeceras.index(origen)
        for origen, destino in columnas.items()
    }

    resultados = []

    for tr in tabla.select("tbody tr"):

        celdas = tr.find_all("td", recursive=False)

        if not celdas:
            continue

        if len(celdas) != len(cabeceras):
            raise ValueError(
                "Fila con número incorrecto de columnas."
            )

        fila = {
            columna: celdas[posicion].get_text(" ", strip=True)
            for columna, posicion in posiciones.items()
        }

        resultados.append(fila)

    return resultados


def descargar_clasificacion_oficial():
    """Descarga todas las páginas de la clasificación oficial."""

    print("\n=== DESCARGA DE LA CLASIFICACIÓN OFICIAL ===")

    url = descubrir_clasificacion_oficial()

    df = descargar_clasificacion(
        url=url,
        carpeta_raw=RAW_CLASIFICACION,
        prefijo="clasificacion",
        destino_csv=CSV_CLASIFICACION,
        extractor=extraer_filas_oficial
    )

    print("\n=== RESUMEN DE LA CLASIFICACIÓN OFICIAL ===")
    print(f"Personas clasificadas: {len(df)}")
    print(f"Columnas: {len(df.columns)}")
    print(f"Filas duplicadas: {df.duplicated().sum()}")
    print(f"CSV generado: {CSV_CLASIFICACION.name}")

    return df


if __name__ == "__main__":

    carreiras = descubrir_carreiras_o4()

    descargar_metadatos_o4(carreiras)

    descargar_novo_mesoiro(carreiras)

    descargar_clasificacion_oficial()