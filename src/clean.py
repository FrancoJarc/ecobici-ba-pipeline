"""Limpieza: transforma los CSV crudos en tablas listas para cargar en PostgreSQL.

Uso:
    python -m src.clean --anio 2025

Entradas (data/raw/):   recorridos_AAAA.csv, usuarios_AAAA.csv, clima_AAAA.csv, feriados_AAAA.csv
Salidas (data/processed/):
    viajes_AAAA.csv      una fila por viaje, solo claves y medidas (tabla de hechos)
    estaciones_AAAA.csv  una fila por estación, con nombre y ubicación canónicos
    usuarios_AAAA.csv    una fila por usuario dado de alta en el año
    clima_AAAA.csv       una fila por día (temperatura y precipitación)
    feriados_AAAA.csv    una fila por feriado nacional

Las reglas aplicadas salen del perfilado documentado en docs/calidad_de_datos.md.
Los recorridos se procesan por chunks para mantener acotado el uso de memoria
(el archivo crudo pesa ~830 MB).
"""

import argparse
import logging

import pandas as pd

from src.config import LAT_CABA, LON_CABA, PROCESSED_DIR, RAW_DIR

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
log = logging.getLogger("clean")

CHUNK_FILAS = 400_000
FORMATO_FECHA = "%Y-%m-%d %H:%M:%S"
SUFIJO_ID = "BAEcobici"
DURACION_MAX_S = 24 * 60 * 60
EDAD_MIN, EDAD_MAX = 15, 90

COLUMNAS_RECORRIDOS = {
    "Id_recorrido": "id_recorrido",
    "duracion_recorrido": "duracion_s",
    "fecha_origen_recorrido": "fecha_origen",
    "id_estacion_origen": "id_estacion_origen",
    "nombre_estacion_origen": "nombre_estacion_origen",
    "direccion_estacion_origen": "direccion_estacion_origen",
    "long_estacion_origen": "long_estacion_origen",
    "lat_estacion_origen": "lat_estacion_origen",
    "fecha_destino_recorrido": "fecha_destino",
    "id_estacion_destino": "id_estacion_destino",
    "nombre_estacion_destino": "nombre_estacion_destino",
    "direccion_estacion_destino": "direccion_estacion_destino",
    "long_estacion_destino": "long_estacion_destino",
    "lat_estacion_destino": "lat_estacion_destino",
    "id_usuario": "id_usuario",
    "modelo_bicicleta": "modelo_bicicleta",
    "género": "genero",
}

COLUMNAS_VIAJES = [
    "id_recorrido", "fecha_origen", "fecha_destino", "duracion_s",
    "id_estacion_origen", "id_estacion_destino", "id_usuario",
    "modelo_bicicleta", "genero", "es_ida_vuelta", "duracion_valida",
]

COLUMNAS_USUARIOS = {
    "ID Cliente": "id_usuario",
    "genero_usuario": "genero",
    "edad_usuario": "edad",
    "fecha_alta": "fecha_alta",
    "hora_alta": "hora_alta",
    "Customer Has Dni (Yes / No)": "tiene_dni",
}


def a_entero(serie: pd.Series) -> pd.Series:
    """Convierte IDs del tipo '146BAEcobici' a entero nullable."""
    return pd.to_numeric(serie.str.removesuffix(SUFIJO_ID), errors="coerce").astype("Int64")


def limpiar_chunk(chunk: pd.DataFrame) -> pd.DataFrame:
    faltantes = set(COLUMNAS_RECORRIDOS) - set(chunk.columns)
    if faltantes:
        raise ValueError(f"El archivo de recorridos no tiene las columnas esperadas: {faltantes}")
    df = chunk.rename(columns=COLUMNAS_RECORRIDOS)

    for col in ["id_recorrido", "id_estacion_origen", "id_estacion_destino", "id_usuario"]:
        df[col] = a_entero(df[col])

    # Los valores >= 1000 vienen con separador de miles ("3,108").
    df["duracion_s"] = pd.to_numeric(
        df["duracion_s"].str.replace(",", "", regex=False), errors="coerce"
    ).astype("Int64")

    for col in ["fecha_origen", "fecha_destino"]:
        df[col] = pd.to_datetime(df[col], format=FORMATO_FECHA, errors="coerce")

    for col in ["long_estacion_origen", "lat_estacion_origen",
                "long_estacion_destino", "lat_estacion_destino"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    for col in ["nombre_estacion_origen", "nombre_estacion_destino",
                "direccion_estacion_origen", "direccion_estacion_destino"]:
        df[col] = df[col].str.strip()

    df["genero"] = df["genero"].fillna("SIN DATO").str.upper()
    df["modelo_bicicleta"] = df["modelo_bicicleta"].str.upper()

    # Flags en lugar de borrar: el análisis decide si los excluye.
    df["es_ida_vuelta"] = (df["id_estacion_origen"] == df["id_estacion_destino"]).fillna(False).astype(bool)
    df["duracion_valida"] = df["duracion_s"].between(1, DURACION_MAX_S).fillna(False).astype(bool)
    return df


def estaciones_desde_chunk(df: pd.DataFrame) -> pd.DataFrame:
    """Extrae (id, nombre, dirección, coordenadas, fecha) de origen y destino."""
    partes = []
    for lado, fecha in [("origen", "fecha_origen"), ("destino", "fecha_destino")]:
        p = df[[f"id_estacion_{lado}", f"nombre_estacion_{lado}", f"direccion_estacion_{lado}",
                f"lat_estacion_{lado}", f"long_estacion_{lado}", fecha]].copy()
        p.columns = ["id_estacion", "nombre", "direccion", "lat", "lon", "visto"]
        partes.append(p)
    est = pd.concat(partes).dropna(subset=["id_estacion", "nombre", "lat", "lon"])
    # Por estación, el registro más reciente con datos completos.
    return est.sort_values("visto").groupby("id_estacion").tail(1)


def limpiar_recorridos(anio: int) -> None:
    entrada = RAW_DIR / f"recorridos_{anio}.csv"
    salida = PROCESSED_DIR / f"viajes_{anio}.csv"
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    estaciones = []
    leidas = escritas = 0
    descartes = {"sin_estacion_destino": 0, "fecha_invalida": 0, "id_invalido": 0}

    for i, chunk in enumerate(pd.read_csv(entrada, chunksize=CHUNK_FILAS, dtype=str)):
        df = limpiar_chunk(chunk)
        leidas += len(df)
        estaciones.append(estaciones_desde_chunk(df))

        sin_destino = df["id_estacion_destino"].isna()
        fecha_mala = df["fecha_origen"].isna() | df["fecha_destino"].isna()
        id_malo = df[["id_recorrido", "id_estacion_origen", "id_usuario"]].isna().any(axis=1)
        descartes["sin_estacion_destino"] += int(sin_destino.sum())
        descartes["fecha_invalida"] += int((fecha_mala & ~sin_destino).sum())
        descartes["id_invalido"] += int((id_malo & ~sin_destino & ~fecha_mala).sum())

        viajes = df.loc[~(sin_destino | fecha_mala | id_malo), COLUMNAS_VIAJES]
        viajes.to_csv(salida, mode="w" if i == 0 else "a", header=(i == 0),
                      index=False, date_format=FORMATO_FECHA)
        escritas += len(viajes)
        log.info("Procesadas %s filas", f"{leidas:,}")

    dim = (pd.concat(estaciones).sort_values("visto").groupby("id_estacion").tail(1)
           .drop(columns="visto").sort_values("id_estacion"))
    # Estaciones sin ubicación válida (p. ej. "[Valet] Galpón", con lat/lon 0,0) son
    # depósitos del operador, no estaciones públicas: se conservan marcadas como no
    # operativas, sin coordenadas, para poder excluir sus viajes en el análisis.
    en_caba = dim["lat"].between(*LAT_CABA) & dim["lon"].between(*LON_CABA)
    dim.loc[~en_caba, ["lat", "lon"]] = None
    dim["es_operativa"] = en_caba
    dim.to_csv(PROCESSED_DIR / f"estaciones_{anio}.csv", index=False)
    if (~en_caba).any():
        log.warning("Estaciones no operativas (sin ubicación válida): %s",
                    dim.loc[~en_caba, ["id_estacion", "nombre"]].to_dict("records"))

    log.info("Viajes: %s leídos, %s escritos, descartes: %s", f"{leidas:,}", f"{escritas:,}", descartes)
    log.info("Estaciones: %s", len(dim))


def limpiar_usuarios(anio: int) -> None:
    df = pd.read_csv(RAW_DIR / f"usuarios_{anio}.csv", dtype=str)
    faltantes = set(COLUMNAS_USUARIOS) - set(df.columns)
    if faltantes:
        raise ValueError(f"El archivo de usuarios no tiene las columnas esperadas: {faltantes}")
    df = df.rename(columns=COLUMNAS_USUARIOS)

    df["id_usuario"] = pd.to_numeric(df["id_usuario"], errors="coerce").astype("Int64")
    edad = pd.to_numeric(df["edad"], errors="coerce")
    fuera_de_rango = ~edad.between(EDAD_MIN, EDAD_MAX)
    df["edad"] = edad.where(~fuera_de_rango).astype("Int64")
    df["fecha_alta"] = pd.to_datetime(df["fecha_alta"] + " " + df["hora_alta"],
                                      format=FORMATO_FECHA, errors="coerce")
    df["tiene_dni"] = df["tiene_dni"].str.strip().str.lower().map({"yes": True, "no": False})
    df["genero"] = df["genero"].fillna("SIN DATO").str.upper()

    df = df.dropna(subset=["id_usuario"]).drop_duplicates("id_usuario")
    df = df[["id_usuario", "genero", "edad", "fecha_alta", "tiene_dni"]]
    df.to_csv(PROCESSED_DIR / f"usuarios_{anio}.csv", index=False, date_format=FORMATO_FECHA)
    log.info("Usuarios: %s escritos, %s edades inválidas o fuera de %s-%s puestas en nulo",
             f"{len(df):,}", int(fuera_de_rango.sum()), EDAD_MIN, EDAD_MAX)


def limpiar_externos(anio: int) -> None:
    """Clima diario y feriados: ya vienen estructurados, solo se tipan y deduplican."""
    clima = pd.read_csv(RAW_DIR / f"clima_{anio}.csv", parse_dates=["fecha"])
    clima = clima.drop_duplicates("fecha").sort_values("fecha")
    clima.to_csv(PROCESSED_DIR / f"clima_{anio}.csv", index=False, date_format="%Y-%m-%d")

    feriados = pd.read_csv(RAW_DIR / f"feriados_{anio}.csv", parse_dates=["fecha"])
    # Un mismo día puede figurar dos veces (p. ej. feriado y puente): se conserva uno.
    feriados = feriados.drop_duplicates("fecha").sort_values("fecha")
    feriados.to_csv(PROCESSED_DIR / f"feriados_{anio}.csv", index=False, date_format="%Y-%m-%d")
    log.info("Clima: %s días. Feriados: %s", len(clima), len(feriados))


def main() -> None:
    parser = argparse.ArgumentParser(description="Limpieza de datos de Ecobici.")
    parser.add_argument("--anio", type=int, default=2025)
    args = parser.parse_args()
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    limpiar_usuarios(args.anio)
    limpiar_externos(args.anio)
    limpiar_recorridos(args.anio)


if __name__ == "__main__":
    main()
