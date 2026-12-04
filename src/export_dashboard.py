"""Exporta las tablas agregadas del dashboard (vistas mart_* de sql/04_marts.sql) a CSV.

Uso:
    python -m src.export_dashboard

Tableau Public en el navegador no se conecta a bases de datos: solo acepta archivos
(CSV o Excel). Estos CSV son chicos (de cientos a miles de filas) y se versionan en
dashboard/data/, así el dashboard se puede reconstruir sin correr todo el pipeline.
"""

import logging

import psycopg
from psycopg import sql

from src.config import ROOT_DIR
from src.load import parametros_conexion

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
log = logging.getLogger("export_dashboard")

SALIDA_DIR = ROOT_DIR / "dashboard" / "data"

# Vista -> criterio de orden del archivo exportado (constantes del código, no input externo).
MARTS = {
    "mart_balance_estacion": "franja, neto_promedio_dia",
    "mart_demanda_diaria": "fecha",
    "mart_demanda_hora": "tipo_dia, hora",
    "mart_cohortes": "dni, cohorte, mes_desde_alta",
    "mart_estaciones_uso": "movimientos_por_dia DESC",
    "mart_corredores": "viajes DESC",
}


def exportar(conn: psycopg.Connection, vista: str, orden: str) -> None:
    destino = SALIDA_DIR / f"{vista.removeprefix('mart_')}.csv"
    consulta = sql.SQL("COPY (SELECT * FROM {} ORDER BY {}) TO STDOUT WITH (FORMAT csv, HEADER)").format(
        sql.Identifier(vista), sql.SQL(orden)
    )
    with open(destino, "wb") as f, conn.cursor() as cur, cur.copy(consulta) as copy:
        for bloque in copy:
            f.write(bloque)
    log.info("Exportado %s", destino.relative_to(ROOT_DIR))


def main() -> None:
    SALIDA_DIR.mkdir(parents=True, exist_ok=True)
    with psycopg.connect(**parametros_conexion()) as conn:
        for vista, orden in MARTS.items():
            exportar(conn, vista, orden)


if __name__ == "__main__":
    main()
