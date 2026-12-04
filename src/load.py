"""Carga: crea el modelo en PostgreSQL y carga las tablas limpias de data/processed.

Uso:
    python -m src.load --anio 2025

Requiere un archivo .env con las credenciales (ver .env.example).

Diseño:
- Carga completa e idempotente: el esquema se recrea y las tablas se cargan de cero
  dentro de una única transacción. Si algo falla, la base queda como estaba.
- Usa COPY en lugar de INSERT: es la forma nativa de PostgreSQL para carga masiva
  (millones de filas en segundos, frente a minutos con inserts).
- Los índices se crean después de cargar los datos.
- Al terminar, compara la cantidad de filas de cada tabla con la de su CSV.
"""

import argparse
import csv
import logging
import os
import sys
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg import sql

from src.config import PROCESSED_DIR, ROOT_DIR

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
log = logging.getLogger("load")

SQL_DIR = ROOT_DIR / "sql"
CHUNK_BYTES = 1024 * 1024
# Tabla -> prefijo del CSV en data/processed. Orden de carga: dimensiones antes que
# la tabla de hechos (claves foráneas).
TABLAS = {
    "estaciones": "estaciones",
    "usuarios": "usuarios",
    "clima_diario": "clima",
    "feriados": "feriados",
    "viajes": "viajes",
}


def parametros_conexion() -> dict:
    load_dotenv(ROOT_DIR / ".env")
    faltantes = [v for v in ["PGHOST", "PGPORT", "PGDATABASE", "PGUSER", "PGPASSWORD"]
                 if not os.getenv(v)]
    if faltantes:
        sys.exit(f"Faltan variables en .env: {', '.join(faltantes)} (ver .env.example)")
    return {
        "host": os.environ["PGHOST"],
        "port": os.environ["PGPORT"],
        "dbname": os.environ["PGDATABASE"],
        "user": os.environ["PGUSER"],
        "password": os.environ["PGPASSWORD"],
    }


def crear_base_si_no_existe(params: dict) -> None:
    nombre = params["dbname"]
    with psycopg.connect(**{**params, "dbname": "postgres"}, autocommit=True) as conn:
        existe = conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", (nombre,)).fetchone()
        if not existe:
            conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(nombre)))
            log.info("Base de datos %s creada", nombre)


def ejecutar_sql(conn: psycopg.Connection, archivo: str) -> None:
    conn.execute((SQL_DIR / archivo).read_text(encoding="utf-8"))
    log.info("Ejecutado %s", archivo)


def copiar_csv(conn: psycopg.Connection, tabla: str, ruta: Path) -> None:
    with open(ruta, encoding="utf-8") as f:
        columnas = f.readline().strip().split(",")
        copy_sql = sql.SQL("COPY {} ({}) FROM STDIN WITH (FORMAT csv)").format(
            sql.Identifier(tabla), sql.SQL(", ").join(map(sql.Identifier, columnas))
        )
        with conn.cursor() as cur, cur.copy(copy_sql) as copy:
            while datos := f.read(CHUNK_BYTES):
                copy.write(datos)
    log.info("Cargada tabla %s desde %s", tabla, ruta.name)


def contar_filas_csv(ruta: Path) -> int:
    # Cuenta registros con el parser CSV (no líneas), porque un campo entre
    # comillas puede contener saltos de línea.
    with open(ruta, encoding="utf-8", newline="") as f:
        return sum(1 for _ in csv.reader(f)) - 1


def verificar_conteos(conn: psycopg.Connection, anio: int) -> bool:
    ok = True
    for tabla in TABLAS:
        en_base = conn.execute(sql.SQL("SELECT count(*) FROM {}").format(sql.Identifier(tabla))).fetchone()[0]
        en_csv = contar_filas_csv(PROCESSED_DIR / f"{TABLAS[tabla]}_{anio}.csv")
        estado = "OK" if en_base == en_csv else "DIFERENCIA"
        ok &= en_base == en_csv
        log.info("[%s] %s: %s filas en la base, %s en el CSV", estado, tabla, f"{en_base:,}", f"{en_csv:,}")
    return ok


def main() -> None:
    parser = argparse.ArgumentParser(description="Carga de Ecobici en PostgreSQL.")
    parser.add_argument("--anio", type=int, default=2025)
    args = parser.parse_args()

    archivos = {t: PROCESSED_DIR / f"{prefijo}_{args.anio}.csv" for t, prefijo in TABLAS.items()}
    faltantes = [str(p) for p in archivos.values() if not p.exists()]
    if faltantes:
        sys.exit(f"No existen los archivos limpios: {faltantes}. Correr antes src.clean y src.validate.")

    params = parametros_conexion()
    crear_base_si_no_existe(params)

    with psycopg.connect(**params) as conn:
        # Esquema + datos en una sola transacción: todo o nada.
        with conn.transaction():
            ejecutar_sql(conn, "01_schema.sql")
            for tabla in TABLAS:
                copiar_csv(conn, tabla, archivos[tabla])
        ejecutar_sql(conn, "02_indices.sql")
        ejecutar_sql(conn, "03_vistas.sql")
        ejecutar_sql(conn, "04_marts.sql")
        conn.commit()

        if not verificar_conteos(conn, args.anio):
            sys.exit("Los conteos no coinciden entre la base y los CSV.")
    log.info("Carga completa.")


if __name__ == "__main__":
    main()
