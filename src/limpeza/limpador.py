""" Orquestra a limpeza das carreiras, inscritos_raw.csv e carreiras_raw.csv segundo o contrato """

from pathlib import Path
import pandas as pd
from src.limpeza.config import (
    COLS_CARREIRA_CLEAN,
    COLS_CARREIRAS_2025_CLEAN,
    COLS_CLASIFICACION_CLEAN,
    COLS_DISTANCIAS_2026_CLEAN,
    COLS_CARREIRAS_CLEAN,
    COLS_INSCRITOS_CLEAN,
    COLS_METEOROLOXIA_CLEAN,
    PRECIP_MAX_MM,
    PRECIP_MIN_MM,
    TEMP_MAX_C,
    TEMP_MIN_C,
    TEMPO_MAX_SEGUNDOS,
    TEMPO_MIN_SEGUNDOS,
)
from src.limpeza.normalizadores import (
    calcular_chuvia,
    limpar_medicion_meteo,
    normalizar_categoria_especial,
    normalizar_dorsal,
    normalizar_fecha,
    normalizar_texto,
    separar_posto_categoria,
    separar_posto_sexo,
    tempo_a_segundos,
)


def limpar_carreira(df_raw: pd.DataFrame) -> pd.DataFrame:
    """Limpa e normaliza o DataFrame dunha carreira individual segundo o contrato."""
    df = df_raw.copy()

    # 1. Renomear 'puesto' a 'p_absoluto' se vén co nome de descarga
    if "puesto" in df.columns and "p_absoluto" not in df.columns:
        df = df.rename(columns={"puesto": "p_absoluto"})

    df["p_absoluto"] = pd.to_numeric(df["p_absoluto"], errors="coerce").astype("Int64")
    df["dorsal"] = df["dorsal"].apply(normalizar_dorsal)

    # 2. Normalización de nome e apelidos (MAIÚSCULAS, sen tildes, sen dobles espazos)
    df["nome"] = df["nome"].apply(normalizar_texto)
    df["apelidos"] = df["apelidos"].apply(normalizar_texto)

    # 3. Separar columna p_sexo (ex: 'M-3' -> sexo='M', p_sexo=3)
    if "p_sexo" in df.columns:
        res_sexo = df["p_sexo"].apply(separar_posto_sexo)
        df["sexo"] = res_sexo.apply(lambda t: t[0])
        df["p_sexo"] = pd.to_numeric(res_sexo.apply(lambda t: t[1]), errors="coerce").astype("Int64")
    else:
        df["sexo"] = None
        df["p_sexo"] = pd.Series([pd.NA] * len(df), dtype="Int64")

    # 4. Separar columna p_categoria (ex: 'MS2M-1')
    if "p_categoria" in df.columns:
        res_cat = df["p_categoria"].apply(separar_posto_categoria)
        df["categoria"] = res_cat.apply(lambda t: normalizar_categoria_especial(t[0]))
        sexo_cat = res_cat.apply(lambda t: t[1])
        df["sexo"] = df["sexo"].fillna(sexo_cat)
        df["p_categoria"] = pd.to_numeric(res_cat.apply(lambda t: t[2]), errors="coerce").astype("Int64")
    else:
        df["categoria"] = "SEN CATEGORIA"
        df["p_categoria"] = pd.Series([pd.NA] * len(df), dtype="Int64")

    df["sexo"] = df["sexo"].apply(lambda x: x.upper() if pd.notna(x) else None)

    # 5. Conversión de tempos a segundos (faltantes/imposibles quedan como NaN sen borrar a fila)
    df["tempo"] = df["tempo"].apply(
        lambda x: tempo_a_segundos(x, TEMPO_MIN_SEGUNDOS, TEMPO_MAX_SEGUNDOS)[0]
    ).astype("float64")

    # 6. Eliminar filas completamente baleiras e duplicados estritos despois de normalizar
    df = df[COLS_CARREIRA_CLEAN].dropna(how="all").drop_duplicates().reset_index(drop=True)
    return df


def limpar_inscritos(df_raw: pd.DataFrame) -> pd.DataFrame:
    """Limpa inscritos_raw.csv -> inscritos_clean.csv."""
    df = df_raw.copy()
    df["nome"] = df["nome"].apply(normalizar_texto)
    df["apelidos"] = df["apelidos"].apply(normalizar_texto)
    df["dorsal"] = df["dorsal"].apply(normalizar_dorsal)
    df = df[COLS_INSCRITOS_CLEAN].dropna(how="all").drop_duplicates().reset_index(drop=True)
    return df


def limpar_carreiras_meta(df_raw: pd.DataFrame) -> pd.DataFrame:
    """Limpa carreiras_raw.csv -> carreiras_clean.csv (fecha dd/mm/yyyy)."""
    df = df_raw.copy()
    df["orde"] = pd.to_numeric(df["orde"], errors="coerce").astype("Int64")
    df["nome"] = df["nome"].apply(normalizar_texto)
    df["fecha"] = df["fecha"].apply(normalizar_fecha)
    df = df[COLS_CARREIRAS_CLEAN].dropna(how="all").drop_duplicates().reset_index(drop=True)
    return df


def executar_pipeline_limpeza(interim_dir: Path, external_dir: Path) -> None:
    """Le de datos/interim, limpa todos os CSVs e gárdaos en datos/external."""
    external_dir.mkdir(parents=True, exist_ok=True)

    # 1. Inscritos
    ruta_inscritos = interim_dir / "inscritos_raw.csv"
    if ruta_inscritos.exists():
        df_ins = pd.read_csv(ruta_inscritos, dtype={"dorsal": str})
        limpar_inscritos(df_ins).to_csv(external_dir / "inscritos_clean.csv", index=False)

    # 2. Metadatos das carreiras
    ruta_carreiras = interim_dir / "carreiras_raw.csv"
    if ruta_carreiras.exists():
        df_car = pd.read_csv(ruta_carreiras)
        limpar_carreiras_meta(df_car).to_csv(external_dir / "carreiras_clean.csv", index=False)

    # 3. Meteoroloxia (O1)
    ruta_meteo = interim_dir / "meteoroloxia_raw.csv"
    if ruta_meteo.exists():
        df_met = pd.read_csv(
            ruta_meteo,
            dtype={
                "id_estacion": str,
                "validacion_temperatura": str,
                "validacion_precipitacion": str,
            },
        )
        limpar_meteoroloxia(df_met).to_csv(external_dir / "meteoroloxia_clean.csv", index=False)

    # 4. San Silvestre (O2)
    ruta_ss = interim_dir / "san_silvestre_raw.csv"
    if ruta_ss.exists():
        df_ss = pd.read_csv(ruta_ss, dtype={"dorsal": str})
        limpar_san_silvestre(df_ss).to_csv(external_dir / "san_silvestre_clean.csv", index=False)

    # 5. Edición anterior 2025 e distancias 2026 (O3)
    ruta_dist_2026 = interim_dir / "distancias_2026_raw.csv"
    if ruta_dist_2026.exists():
        df_d26 = pd.read_csv(ruta_dist_2026)
        limpar_distancias_2026(df_d26).to_csv(external_dir / "distancias_2026_clean.csv", index=False)

    dir_2025_in = interim_dir / "edicion_2025"
    if dir_2025_in.exists():
        dir_2025_out = external_dir / "edicion_2025"
        dir_2025_out.mkdir(parents=True, exist_ok=True)

        ruta_carr_2025 = dir_2025_in / "carreiras_raw.csv"
        if ruta_carr_2025.exists():
            df_c25 = pd.read_csv(ruta_carr_2025)
            limpar_carreiras_2025(df_c25).to_csv(dir_2025_out / "carreiras_clean.csv", index=False)

        for ruta_raw in sorted(dir_2025_in.glob("carreira_*_raw.csv")):
            nome_clean = ruta_raw.name.replace("_raw.csv", "_clean.csv")
            df_raw = pd.read_csv(ruta_raw, dtype={"dorsal": str})
            limpar_carreira(df_raw).to_csv(dir_2025_out / nome_clean, index=False)

    # 6. Resultados de cada carreira de 2026
    excluidos = {
        "inscritos_raw.csv",
        "carreiras_raw.csv",
        "meteoroloxia_raw.csv",
        "san_silvestre_raw.csv",
        "distancias_2026_raw.csv",
    }

    # 7: Clasificación oficial e Novo Mesoiro 2026
    interim_clasif = interim_dir / "clasificacion"
    if interim_clasif.exists():
        external_clasif = external_dir / "clasificacion"
        external_clasif.mkdir(parents=True, exist_ok=True)

        ruta_clasif_raw = interim_clasif / "clasificacion_raw.csv"
        if ruta_clasif_raw.exists():
            df_clasif = pd.read_csv(ruta_clasif_raw, dtype=str)
            df_clasif_clean = limpar_clasificacion(df_clasif)
            df_clasif_clean.to_csv(
                external_clasif / "clasificacion_clean.csv",
                index=False,
                encoding="utf-8",
            )

        ruta_nm_raw = interim_clasif / "carreira_07_raw.csv"
        if ruta_nm_raw.exists():
            df_nm = pd.read_csv(ruta_nm_raw, dtype={"dorsal": "string"})
            df_nm_clean = limpar_carreira(df_nm)
            df_nm_clean.to_csv(
                external_clasif / "carreira_07_clean.csv",
                index=False,
                encoding="utf-8",
            )

        ruta_meta_o4 = interim_clasif / "carreiras_raw.csv"
        if ruta_meta_o4.exists():
            df_meta_o4 = pd.read_csv(ruta_meta_o4)
            df_meta_o4_clean = limpar_carreiras_2025(df_meta_o4)
            df_meta_o4_clean.to_csv(
                external_clasif / "carreiras_clean.csv",
                index=False,
                encoding="utf-8",
            )
    
    for arquivo in sorted(interim_dir.glob("*.csv")):
        if arquivo.name in excluidos:
            continue
        df_raw = pd.read_csv(arquivo, dtype={"dorsal": str})
        df_clean = limpar_carreira(df_raw)
        nome_saida = arquivo.name.replace("_raw", "_clean")
        if nome_saida == arquivo.name:
            nome_saida = f"{arquivo.stem}_clean.csv"
        df_clean.to_csv(external_dir / nome_saida, index=False)



""" Limpeza de datos meteorolóxicos """

def limpar_meteoroloxia(df_raw: pd.DataFrame) -> pd.DataFrame:
    """Limpa meteoroloxia_raw.csv -> meteoroloxia_clean.csv segundo o contrato."""
    df = df_raw.copy()

    df["orde"] = pd.to_numeric(df["orde"], errors="coerce").astype("Int64")
    df["fecha"] = df["fecha"].apply(normalizar_fecha)
    df["id_estacion"] = df["id_estacion"].apply(normalizar_dorsal)
    df["nome_estacion"] = df["nome_estacion"].apply(normalizar_texto)

    for col_val in ("validacion_temperatura", "validacion_precipitacion"):
        df[col_val] = df[col_val].apply(normalizar_dorsal)

    df["temperatura_c"] = df.apply(
        lambda r: limpar_medicion_meteo(
            r["temperatura_c"], r["validacion_temperatura"], TEMP_MIN_C, TEMP_MAX_C
        ),
        axis=1,
    ).astype("float64")

    df["precipitacion_mm"] = df.apply(
        lambda r: limpar_medicion_meteo(
            r["precipitacion_mm"], r["validacion_precipitacion"], PRECIP_MIN_MM, PRECIP_MAX_MM
        ),
        axis=1,
    ).astype("float64")

    df["chuvia"] = df["precipitacion_mm"].apply(calcular_chuvia).astype("boolean")

    df = df[COLS_METEOROLOXIA_CLEAN].dropna(how="all").drop_duplicates().reset_index(drop=True)
    return df


""" Limpeza de datos da carreira San Silvestre """
def limpar_san_silvestre(df_raw: pd.DataFrame) -> pd.DataFrame:
    """Limpa san_silvestre_raw.csv -> san_silvestre_clean.csv segundo o contrato."""
    return limpar_carreira(df_raw)


""" Limpeza de datos de carreiras 2025 e distancias 2026 """

def limpar_carreiras_2025(df_raw: pd.DataFrame) -> pd.DataFrame:
    """Limpa edicion_2025/carreiras_raw.csv -> edicion_2025/carreiras_clean.csv."""
    df = df_raw.copy()
    df["orde"] = pd.to_numeric(df["orde"], errors="coerce").astype("Int64")
    df["nome"] = df["nome"].apply(normalizar_texto).astype("string")
    df["fecha"] = df["fecha"].apply(normalizar_fecha).astype("string")
    df["distancia_m"] = pd.to_numeric(df["distancia_m"], errors="coerce").astype("Int64")
    return df[COLS_CARREIRAS_2025_CLEAN].drop_duplicates().reset_index(drop=True)


def limpar_distancias_2026(df_raw: pd.DataFrame) -> pd.DataFrame:
    """Limpa distancias_2026_raw.csv -> distancias_2026_clean.csv."""
    df = df_raw.copy()
    df["orde"] = pd.to_numeric(df["orde"], errors="coerce").astype("Int64")
    df["distancia_m"] = pd.to_numeric(df["distancia_m"], errors="coerce").astype("Int64")
    return df[COLS_DISTANCIAS_2026_CLEAN].drop_duplicates().reset_index(drop=True)


def limpar_clasificacion(df: pd.DataFrame) -> pd.DataFrame:
    """
    Limpa e normaliza a clasificación individual oficial do circuíto (O4).
    """
    df = df.copy()
    df = df.drop_duplicates()

    df["p_absoluto"] = pd.to_numeric(df["puesto"], errors="coerce").astype("Int64")
    df["nome"] = df["nome"].apply(normalizar_texto).astype("string")
    df["apelidos"] = df["apelidos"].apply(normalizar_texto).astype("string")

    df["puntos"] = (
        df["puntos"]
        .astype(str)
        .str.strip()
        .str.replace(",", ".", regex=False)
    )
    df["puntos"] = pd.to_numeric(df["puntos"], errors="coerce").astype("float64")

    num_probas_num = pd.to_numeric(
        df["num_probas"].astype(str).str.strip().str.replace(",", ".", regex=False),
        errors="coerce",
    )
    df["num_probas"] = num_probas_num.round().astype("Int64")

    res_sexo = df["p_sexo"].apply(separar_posto_sexo)
    df["sexo"] = res_sexo.apply(lambda t: t[0])
    df["p_sexo"] = pd.to_numeric(res_sexo.apply(lambda t: t[1]), errors="coerce").astype("Int64")

    res_cat = df["p_categoria"].apply(separar_posto_categoria)
    df["categoria"] = res_cat.apply(lambda t: normalizar_categoria_especial(t[0])).astype("string")
    sexo_cat = res_cat.apply(lambda t: t[1])
    df["sexo"] = df["sexo"].fillna(sexo_cat).apply(lambda x: x.upper() if pd.notna(x) else None).astype("string")
    df["p_categoria"] = pd.to_numeric(res_cat.apply(lambda t: t[2]), errors="coerce").astype("Int64")

    df = df.drop_duplicates(subset=["p_absoluto", "nome", "apelidos"])
    return df[COLS_CLASIFICACION_CLEAN].reset_index(drop=True)
