""" Rutas e constantes. """
from pathlib import Path

# Rutas base relativas á raíz do proxecto
ROOT_DIR = Path(__file__).resolve().parents[2]
INTERIM_DIR = ROOT_DIR / "datos" / "interim"
EXTERNAL_DIR = ROOT_DIR / "datos" / "external"

# Esquemas finais esixidos polo Contrato de Datos
COLS_CARREIRA_CLEAN = [
    "p_absoluto",
    "dorsal",
    "nome",
    "apelidos",
    "sexo",
    "p_sexo",
    "categoria",
    "p_categoria",
    "tempo",
]

COLS_INSCRITOS_CLEAN = ["nome", "apelidos", "dorsal"]
COLS_CARREIRAS_CLEAN = ["orde", "nome", "fecha"]

# Limiares razoables para detección de valores imposibles (en segundos)
TEMPO_MIN_SEGUNDOS = 600     # 10 min
TEMPO_MAX_SEGUNDOS = 14400   # 4 horas


# Esquema final esixido polo Contrato de Datos para meteoroloxía
COLS_METEOROLOXIA_CLEAN = [
    "orde",
    "fecha",
    "id_estacion",
    "nome_estacion",
    "temperatura_c",
    "precipitacion_mm",
    "validacion_temperatura",
    "validacion_precipitacion",
    "chuvia",
]

# Limiares razoables para detección de valores imposibles (temperatura en ºC, precipitación en mm)
TEMP_MIN_C = -15.0
TEMP_MAX_C = 45.0
PRECIP_MIN_MM = 0.0
PRECIP_MAX_MM = 300.0


COLS_CARREIRAS_2025_CLEAN = ["orde", "nome", "fecha", "distancia_m"]
COLS_DISTANCIAS_2026_CLEAN = ["orde", "distancia_m"]


COLS_CLASIFICACION_CLEAN = [
    "p_absoluto",
    "nome",
    "apelidos",
    "puntos",
    "num_probas",
    "sexo",
    "p_sexo",
    "categoria",
    "p_categoria",
]