""" Funcions con pandas para detectar nulos, duplicados, formatos erroneos e validar o contrato sen exponer nomes """

from pathlib import Path
import pandas as pd
from src.limpeza.config import (
    COLS_CARREIRA_CLEAN,
    COLS_CARREIRAS_CLEAN,
    COLS_CLASIFICACION_CLEAN,
    COLS_INSCRITOS_CLEAN,
    COLS_METEOROLOXIA_CLEAN,
    TEMPO_MAX_SEGUNDOS,
    TEMPO_MIN_SEGUNDOS,
    COLS_CARREIRAS_2025_CLEAN,
    COLS_DISTANCIAS_2026_CLEAN,
)
from src.limpeza.normalizadores import normalizar_texto, tempo_a_segundos


def perfilar_carreira(df: pd.DataFrame, nome_arquivo: str) -> dict:
    """
    Analiza a calidade dunha carreira antes da limpeza sen exponer datos persoais (RGPD).
    """
    n_filas = len(df)
    nulos_por_col = df.isna().sum().to_dict()
    dup_filas = int(df.duplicated().sum())
    dup_dorsal = int(df["dorsal"].dropna().duplicated().sum()) if "dorsal" in df.columns else 0

    estados_tempo = (
        df["tempo"]
        .apply(lambda x: tempo_a_segundos(x, TEMPO_MIN_SEGUNDOS, TEMPO_MAX_SEGUNDOS)[1])
        .value_counts()
        .to_dict()
    )

    nomes_non_norm = 0
    for col in ("nome", "apelidos"):
        if col in df.columns:
            nomes_non_norm += int(
                df[col].dropna().apply(lambda x: str(x) != normalizar_texto(x)).sum()
            )

    return {
        "arquivo": nome_arquivo,
        "total_filas": n_filas,
        "nulos": nulos_por_col,
        "duplicados_exactos": dup_filas,
        "dorsais_duplicados": dup_dorsal,
        "estados_tempo": estados_tempo,
        "textos_sen_normalizar": nomes_non_norm,
    }


def xerar_resumo_calidade(perfis: list[dict]) -> pd.DataFrame:
    """Converte a lista de perfis nun DataFrame seguro para mostrar no notebook."""
    filas = []
    for p in perfis:
        filas.append({
            "arquivo": p["arquivo"],
            "filas": p["total_filas"],
            "dup_exactos": p["duplicados_exactos"],
            "dup_dorsal": p["dorsais_duplicados"],
            "tempos_validos": p["estados_tempo"].get("VALIDO", 0),
            "tempos_faltantes": p["estados_tempo"].get("FALTANTE", 0),
            "tempos_imposibles": p["estados_tempo"].get("IMPOSIBLE", 0),
            "tempos_fmt_invalido": p["estados_tempo"].get("FORMATO_INVALIDO", 0),
            "textos_sen_normalizar": p["textos_sen_normalizar"],
        })
    return pd.DataFrame(filas)


def auditar_taboa_clean(ruta_csv: Path) -> tuple[pd.DataFrame, list[str]]:
    """
    Verifica un CSV limpo de datos/external contra o Contrato de Datos.
    """
    nome_arq = ruta_csv.name
    erros: list[str] = []

    if nome_arq == "inscritos_clean.csv":
        cols_esperadas = COLS_INSCRITOS_CLEAN
        tipos_esperados = {"nome": "string", "apelidos": "string", "dorsal": "string"}
    elif nome_arq == "distancias_2026_clean.csv":
        cols_esperadas = COLS_DISTANCIAS_2026_CLEAN
        tipos_esperados = {"orde": "Int64", "distancia_m": "Int64"}
    elif nome_arq == "carreiras_clean.csv" and ruta_csv.parent.name in {"edicion_2025", "clasificacion"}:
        cols_esperadas = COLS_CARREIRAS_2025_CLEAN
        tipos_esperados = {"orde": "Int64", "nome": "string", "fecha": "string", "distancia_m": "Int64"}
    elif nome_arq == "carreiras_clean.csv":
        cols_esperadas = COLS_CARREIRAS_CLEAN
        tipos_esperados = {"orde": "Int64", "nome": "string", "fecha": "string"}
    elif nome_arq == "meteoroloxia_clean.csv":
        cols_esperadas = COLS_METEOROLOXIA_CLEAN
        tipos_esperados = {
            "orde": "Int64",
            "fecha": "string",
            "id_estacion": "string",
            "nome_estacion": "string",
            "temperatura_c": "float64",
            "precipitacion_mm": "float64",
            "validacion_temperatura": "string",
            "validacion_precipitacion": "string",
            "chuvia": "boolean",
        }
    elif nome_arq == "clasificacion_clean.csv":
        cols_esperadas = COLS_CLASIFICACION_CLEAN
        tipos_esperados = {
            "p_absoluto": "Int64",
            "nome": "string",
            "apelidos": "string",
            "puntos": "float64",
            "num_probas": "Int64",
            "sexo": "string",
            "p_sexo": "Int64",
            "categoria": "string",
            "p_categoria": "Int64",
        }
    else:
        cols_esperadas = COLS_CARREIRA_CLEAN
        tipos_esperados = {
            "p_absoluto": "Int64",
            "dorsal": "string",
            "nome": "string",
            "apelidos": "string",
            "sexo": "string",
            "p_sexo": "Int64",
            "categoria": "string",
            "p_categoria": "Int64",
            "tempo": "float64",
        }

    df = pd.read_csv(
        ruta_csv,
        dtype={
            "dorsal": "string",
            "id_estacion": "string",
            "validacion_temperatura": "string",
            "validacion_precipitacion": "string",
        },
    )
    for col, tipo in tipos_esperados.items():
        if col in df.columns:
            if tipo == "Int64":
                df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")
            elif tipo == "float64":
                df[col] = pd.to_numeric(df[col], errors="coerce").astype("float64")
            elif tipo == "string":
                df[col] = df[col].astype("string")
            elif tipo == "boolean":
                df[col] = df[col].astype("boolean")

    if list(df.columns) != cols_esperadas:
        erros.append(f"Esquema non coincide co contrato. Esperado: {cols_esperadas} | Actual: {list(df.columns)}")

    dups = int(df.duplicated().sum())
    if dups > 0:
        erros.append(f"Atopáronse {dups} filas duplicadas.")

    for col in ("nome", "apelidos", "categoria", "sexo", "nome_estacion"):
        if col in df.columns:
            serie = df[col].dropna()
            non_norm = serie[serie.apply(lambda x: str(x) != normalizar_texto(x))]
            if len(non_norm) > 0:
                erros.append(f"Columna '{col}' ten {len(non_norm)} valores sen normalizar (tildes, minúsculas ou espazos).")

    if "dorsal" in df.columns:
        dorsais_lixo = df["dorsal"].dropna()
        dorsais_lixo = dorsais_lixo[dorsais_lixo.str.lower().isin({"nan", "none", ""}) | dorsais_lixo.str.endswith(".0")]
        if len(dorsais_lixo) > 0:
            erros.append(f"Columna 'dorsal' contén {len(dorsais_lixo)} valores mal formateados.")

    if "tempo" in df.columns:
        tempos_validos = df["tempo"].dropna()
        fora_rango = tempos_validos[(tempos_validos < TEMPO_MIN_SEGUNDOS) | (tempos_validos > TEMPO_MAX_SEGUNDOS)]
        if len(fora_rango) > 0:
            erros.append(f"Columna 'tempo' contén {len(fora_rango)} valores fóra de rango [{TEMPO_MIN_SEGUNDOS}s, {TEMPO_MAX_SEGUNDOS}s].")

    if "fecha" in df.columns:
        datas = df["fecha"].dropna()
        datas_mal = datas[~datas.str.match(r"^\d{2}/\d{2}/\d{4}$")]
        if len(datas_mal) > 0:
            erros.append(f"Columna 'fecha' ten {len(datas_mal)} datas que non cumpren dd/mm/yyyy.")

    taboa_tipos = pd.DataFrame({
        "Columna": df.columns,
        "Tipo (dtype)": [str(df[c].dtype) for c in df.columns],
        "Non nulos": [int(df[c].notna().sum()) for c in df.columns],
        "Nulos (NaN)": [int(df[c].isna().sum()) for c in df.columns],
        "Unicos": [int(df[c].nunique(dropna=True)) for c in df.columns],
    })

    return taboa_tipos, erros