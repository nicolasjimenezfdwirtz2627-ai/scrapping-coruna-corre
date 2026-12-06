import hashlib
import hmac
import os
from pathlib import Path

import numpy as np
import pandas as pd
from dotenv import load_dotenv


def pseudonimizar(clave: str, key: bytes) -> str:
    return hmac.new(key, clave.encode(), hashlib.sha256).hexdigest()[:12]

def integrar_clasificacion_circuito(
    df_6_carreiras: pd.DataFrame,
    inscritos: pd.DataFrame,
    key: bytes,
) -> tuple[pd.DataFrame, pd.DataFrame] | None:
    """
    O4. Integra a clasificación oficial do circuíto e calcula a clasificación
    propia a partir das 7 carreiras de 2026 (incluíndo Novo Mesoiro) e o regulamento.
    """
    dir_clasif = Path("datos/external/clasificacion")
    ruta_oficial = dir_clasif / "clasificacion_clean.csv"
    ruta_nm = dir_clasif / "carreira_07_clean.csv"
    ruta_meta_o4 = dir_clasif / "carreiras_clean.csv"

    if not (ruta_oficial.exists() and ruta_nm.exists() and ruta_meta_o4.exists()):
        return None

    df_of = pd.read_csv(ruta_oficial)
    df_of["nome_completo"] = df_of["nome"].fillna("") + " " + df_of["apelidos"].fillna("")
    df_of["persoa"] = ("NOME_" + df_of["nome_completo"]).apply(lambda c: pseudonimizar(c, key))

    for col in ["p_absoluto", "num_probas", "p_sexo", "p_categoria"]:
        if col in df_of.columns:
            df_of[col] = pd.to_numeric(df_of[col], errors="coerce").round().astype("Int64")
    df_of["puntos"] = pd.to_numeric(df_of["puntos"], errors="coerce").astype("Int64")

    cols_oficial = [
        "persoa",
        "p_absoluto",
        "sexo",
        "p_sexo",
        "categoria",
        "p_categoria",
        "puntos",
        "num_probas",
    ]
    clasificacion_oficial = df_of[cols_oficial].copy()
    clasificacion_oficial.to_csv("datos/clean/clasificacion_oficial.csv", index=False)

    df_nm = pd.read_csv(ruta_nm)
    df_nm["carreira"] = "7 NOVO MESOIRO"
    df_nm["orde"] = 7

    df_base_o4 = df_6_carreiras.copy()
    df_base_o4["orde"] = pd.to_numeric(df_base_o4["carreira"].str.split().str[0], errors="coerce").astype("Int64")

    df_7 = pd.concat([df_base_o4, df_nm], ignore_index=True)
    for col in ["p_absoluto", "p_sexo", "p_categoria", "tempo"]:
        if col in df_7.columns:
            df_7[col] = pd.to_numeric(df_7[col], errors="coerce").round().astype("Int64")

    # Engadir distancia de cada proba
    meta_o4 = pd.read_csv(ruta_meta_o4)
    meta_o4["orde"] = pd.to_numeric(meta_o4["orde"], errors="coerce").astype("Int64")
    meta_o4["distancia_m"] = pd.to_numeric(meta_o4["distancia_m"], errors="coerce").astype("Int64")
    df_7 = pd.merge(df_7, meta_o4[["orde", "distancia_m"]], on="orde", how="left", validate="m:1")

    inscritos_unicos = inscritos[["dorsal"]].dropna().drop_duplicates(subset=["dorsal"])
    df_circ = pd.merge(df_7, inscritos_unicos, on="dorsal", how="inner", validate="m:1")
    df_circ = df_circ[df_circ["tempo"].notna()].copy()

    df_circ = df_circ.sort_values(["orde", "tempo", "p_absoluto"], ascending=[True, True, True])
    df_circ["puntos_proba"] = df_circ.groupby("orde").cumcount() + 1

    df_circ["nome_completo"] = df_circ["nome"].fillna("") + " " + df_circ["apelidos"].fillna("")
    df_circ["persoa"] = ("NOME_" + df_circ["nome_completo"]).apply(lambda c: pseudonimizar(c, key))

    MIN_PROBAS_CIRCUITO = 5

    def resumir_corredor(grupo: pd.DataFrame) -> pd.Series:
        g_ord = grupo.sort_values("puntos_proba", ascending=True)
        n_probas = len(g_ord)
        puntos_totais = float(g_ord["puntos_proba"].head(MIN_PROBAS_CIRCUITO).sum())
        dist_total = int(g_ord["distancia_m"].fillna(0).sum())
        ultima = g_ord.iloc[-1]
        return pd.Series({
            "sexo": ultima["sexo"],
            "categoria": ultima["categoria"],
            "puntos": puntos_totais,
            "num_probas": n_probas,
            "distancia_total_m": dist_total,
        })

    calc = (
        df_circ.groupby("persoa", as_index=False)
        .apply(resumir_corredor, include_groups=False)
    )
    calc = calc[calc["num_probas"] >= MIN_PROBAS_CIRCUITO].copy()

    calc = calc.sort_values(["puntos", "num_probas"], ascending=[True, False]).reset_index(drop=True)
    calc["p_absoluto"] = pd.Series(np.arange(len(calc)) + 1, index=calc.index, dtype="Int64")
    calc["p_sexo"] = pd.Series(calc.groupby("sexo", dropna=False).cumcount() + 1, index=calc.index, dtype="Int64")
    calc["p_categoria"] = pd.Series(calc.groupby("categoria", dropna=False).cumcount() + 1, index=calc.index, dtype="Int64")
    calc["num_probas"] = pd.to_numeric(calc["num_probas"], errors="coerce").astype("Int64")
    calc["distancia_total_m"] = pd.to_numeric(calc["distancia_total_m"], errors="coerce").astype("Int64")

    cols_calculada = [
        "persoa",
        "p_absoluto",
        "sexo",
        "p_sexo",
        "categoria",
        "p_categoria",
        "puntos",
        "num_probas",
        "distancia_total_m",
    ]
    clasificacion_calculada = calc[cols_calculada].copy()
    clasificacion_calculada.to_csv("datos/clean/clasificacion_calculada.csv", index=False)

    print(
        f"Clasificación O4 integrada: oficial={len(clasificacion_oficial)} clasificados, "
        f"calculada={len(clasificacion_calculada)} clasificados"
    )
    return clasificacion_oficial, clasificacion_calculada


def executar_integracion():
    ENV = Path(".env")
    load_dotenv(ENV)
    key = os.getenv("KEY").encode()

    torre_hercules = pd.read_csv("datos/external/carreira_01_clean.csv")
    matogrande = pd.read_csv("datos/external/carreira_02_clean.csv")
    san_pedro_de_visma = pd.read_csv("datos/external/carreira_03_clean.csv")
    os_rosales = pd.read_csv("datos/external/carreira_04_clean.csv")
    volta_a_oza = pd.read_csv("datos/external/carreira_05_clean.csv")
    ventorrillo = pd.read_csv("datos/external/carreira_06_clean.csv")
    carreiras = pd.read_csv("datos/external/carreiras_clean.csv")
    inscritos = pd.read_csv("datos/external/inscritos_clean.csv")

    df_junto = pd.concat(
        [
            torre_hercules.assign(carreira="1 TORRE HERCULES"),
            matogrande.assign(carreira="2 MATOGRANDE"),
            san_pedro_de_visma.assign(carreira="3 SAN PEDRO DE VISMA"),
            os_rosales.assign(carreira="4 OS ROSALES"),
            volta_a_oza.assign(carreira="5 VOLTA A OZA"),
            ventorrillo.assign(carreira="6 VENTORRILLO"),
        ],
        ignore_index=True,
    )
    filas_totales = len(df_junto)

    for col in ["p_absoluto", "p_sexo", "tempo"]:
        if col in df_junto.columns:
            df_junto[col] = pd.to_numeric(df_junto[col], errors="coerce").round().astype("Int64")

    inscritos_unicos = inscritos[["dorsal"]].dropna().drop_duplicates(subset=["dorsal"])

    df_cruzado = pd.merge(
        df_junto,
        inscritos_unicos,
        how="left",
        on="dorsal",
        validate="m:1",
        indicator=True,
    )

    df_cruzado["tipo"] = np.where(df_cruzado["_merge"] == "both", "circuito", "proba")

    filas_circuito = (df_cruzado["tipo"] == "circuito").sum()
    filas_proba = (df_cruzado["tipo"] == "proba").sum()
    print(f"Total participacións: {filas_totales}, circuito: {filas_circuito}, proba: {filas_proba}")

    df_cruzado["nome_completo"] = df_cruzado["nome"].fillna("") + " " + df_cruzado["apelidos"].fillna("")
    proba = df_cruzado[df_cruzado["tipo"] == "proba"]

    dorsales_reutilizados = (proba.groupby("dorsal")["nome_completo"].nunique() > 1).sum()
    personas_varios_dorsales = (proba.groupby("nome_completo")["dorsal"].nunique() > 1).sum()

    print(f"Dorsales reutilizados entre probas: {dorsales_reutilizados}")
    print(f"Corredores por proba con distintos dorsais: {personas_varios_dorsales}")

    if dorsales_reutilizados == 0 and personas_varios_dorsales == 0:
        df_cruzado["clave_persoa"] = "DORSAL_" + df_cruzado["dorsal"].astype(str)
    else:
        df_cruzado["clave_persoa"] = np.where(
            df_cruzado["tipo"] == "circuito",
            "DORSAL_" + df_cruzado["dorsal"].astype(str),
            "NOME_" + df_cruzado["nome_completo"],
        )

    casos_dubidosos = (df_cruzado.groupby(["carreira", "clave_persoa"]).size() > 1).sum()
    print(f"Casos dubidosos (mesma clave na mesma carreira): {casos_dubidosos}")

    df_cruzado["persoa"] = df_cruzado["clave_persoa"].apply(lambda c: pseudonimizar(c, key))

    columnas_borrar = ["nome", "apelidos", "nome_completo", "dorsal", "clave_persoa", "_merge"]
    participacions = df_cruzado.drop(columns=[col for col in columnas_borrar if col in df_cruzado.columns])

    assert len(participacions) == filas_totales, "Erro: perdéronse ou duplicáronse filas ao unir."

    os.makedirs("datos/clean", exist_ok=True)
    participacions.to_csv("datos/clean/participacions.csv", index=False)
    carreiras.to_csv("datos/clean/carreiras.csv", index=False)

    integrar_clasificacion_circuito(df_junto, inscritos, key)

    os.makedirs("output", exist_ok=True)

    tabla_prensa = (
        participacions.groupby(["carreira", "sexo", "categoria"], observed=True, dropna=False)
        .size()
        .reset_index(name="participantes")
    )
    tabla_prensa.to_csv("output/prensa_participacion.csv", index=False, encoding="utf-8")

    df_inv = participacions.dropna(subset=["sexo"]).copy()

    cat = df_inv["categoria"].fillna("OUTRA")
    condicions = [
        cat.str.startswith("SUB"),
        cat.str.startswith("SNR"),
        cat.str.startswith(("MS1", "MS2")),
    ]
    valores = ["SUB20-23", "SENIOR", "MASTER_1_2"]
    df_inv["grupo_idade"] = np.select(condicions, valores, default="MASTER_3_PLUS_ESP")

    cols_inv = ["persoa", "carreira", "tipo", "sexo", "grupo_idade", "tempo"]
    df_inv = df_inv[[c for c in cols_inv if c in df_inv.columns]]

    k_grupos = df_inv.groupby(["carreira", "sexo", "grupo_idade"]).size()
    k = int(k_grupos[k_grupos > 0].min())
    print(f"O valor de k para investigación (carreira, sexo, grupo_idade) é: {k}")
    df_inv.to_csv("output/investigacion_rendemento.csv", index=False, encoding="utf-8")

    cols_org = ["dorsal", "nome", "apelidos", "carreira", "tipo"]
    df_org = df_cruzado[[c for c in cols_org if c in df_cruzado.columns]]
    df_org.to_csv("output/organizacion_participacions.csv", index=False, encoding="utf-8")

    return participacions, carreiras
