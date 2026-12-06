"""Punto de entrada único del pipeline."""

from src.descarga.config import INTERIM, NUM_CARREIRAS
from src.descarga.carreiras import (
    descubrir_carreiras,
    descubrir_absolutas,
    descargar_resultados,
    descargar_metadatos,
)
from src.descarga.clasificacion import (
    descubrir_carreiras_o4,
    descargar_metadatos_o4,
    descargar_novo_mesoiro,
    descargar_clasificacion_oficial,
)
from src.descarga.inscritos import descargar_inscritos
from src.descarga.edicion_anterior import (
    descubrir_edicion_anterior,
    descargar_metadatos_2025,
    descargar_distancias_2026,
    descargar_resultados_2025,
)
from src.descarga.san_silvestre import descargar_san_silvestre
from src.descarga.meteoroloxia import descargar_meteoroloxia
from src.limpeza.config import EXTERNAL_DIR, INTERIM_DIR
from src.limpeza.limpador import executar_pipeline_limpeza
from src.integracion.integrar import executar_integracion

def descargar_datos() -> None:

    print("=" * 60)
    print("CORUÑA CORRE 2026 - DESCARGA DE DATOS")
    print("=" * 60)

    carreiras = descubrir_carreiras()
    carreiras = descubrir_absolutas(carreiras)

    if len(carreiras) != NUM_CARREIRAS:
        raise ValueError("Número incorrecto de carreras.")

    total_participacions = 0
    resumen = []

    for carreira in carreiras:
        df = descargar_resultados(carreira)
        total_participacions += len(df)
        resumen.append({
            "orde": carreira["orde"],
            "nome": carreira["nome"],
            "participacions": len(df),
        })

    df_carreiras = descargar_metadatos(carreiras)
    df_inscritos = descargar_inscritos()
    descargar_san_silvestre()
    descargar_meteoroloxia()

    carreiras_2025 = descubrir_edicion_anterior()
    descargar_metadatos_2025(carreiras_2025)
    descargar_distancias_2026()
    descargar_resultados_2025(carreiras_2025)

    carreiras_o4 = descubrir_carreiras_o4()
    descargar_metadatos_o4(carreiras_o4)
    descargar_novo_mesoiro(carreiras_o4)
    descargar_clasificacion_oficial()

    print("\n" + "=" * 60)
    print("RESUMEN FINAL DEL PIPELINE")
    print("=" * 60)

    for carreira in resumen:
        print(
            f"{carreira['orde']}. "
            f"{carreira['nome']}: "
            f"{carreira['participacions']} participaciones"
        )

    print(f"\nCarreras procesadas: {len(df_carreiras)}")
    print(f"Participaciones totales: {total_participacions}")
    print(f"Inscritos en el circuito: {len(df_inscritos)}")
    print(f"Archivos CSV generados: {len(resumen) + 11}")
    print(f"Directorio de salida: {INTERIM}")
    print("\nDescarga completada correctamente.")


def limpar_datos() -> None:

    executar_pipeline_limpeza(INTERIM_DIR, EXTERNAL_DIR)
    print(f"Limpeza completada. Arquivos gardados en: {EXTERNAL_DIR}")

def integrar_datos() -> None:

    executar_integracion()
    print("Integración completada correctamente.")


def main() -> None:

    descargar_datos()
    limpar_datos()
    integrar_datos()


if __name__ == "__main__":
    main()