"""Validación: controles de calidad sobre los datos limpios antes de la carga.

Uso:
    python -m src.validate --anio 2025

Cada regla se evalúa sobre data/processed/. Si alguna regla crítica falla, el
proceso termina con código de salida 1, de modo que una orquestación posterior
(script, Airflow) no cargue datos inválidos en la base.

Las advertencias no bloquean la carga: describen datos válidos pero atípicos
(p. ej. duraciones > 24 h) que el análisis trata con los flags de la tabla de viajes.
"""

import argparse
import logging
import sys
from dataclasses import dataclass

import pandas as pd

from src.config import LAT_CABA, LON_CABA, PROCESSED_DIR

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
log = logging.getLogger("validate")

CHUNK_FILAS = 500_000
VIAJES_MINIMOS_POR_MES = 50_000  # el mes más bajo de 2025 tuvo ~150 mil


@dataclass
class Resultado:
    regla: str
    ok: bool
    detalle: str
    critica: bool = True


def validar_viajes(anio: int, ids_estaciones: set, ids_no_operativas: set) -> list[Resultado]:
    ruta = PROCESSED_DIR / f"viajes_{anio}.csv"
    vistos: set = set()
    duplicados = nulos_clave = destino_antes = fuera_de_anio = sin_estacion = 0
    duracion_invalida = filas = a_no_operativas = 0
    por_mes = pd.Series(dtype="int64")

    for chunk in pd.read_csv(ruta, chunksize=CHUNK_FILAS,
                             parse_dates=["fecha_origen", "fecha_destino"]):
        filas += len(chunk)
        ids = chunk["id_recorrido"]
        duplicados += int(ids.duplicated().sum() + ids.isin(vistos).sum())
        vistos.update(ids)

        claves = ["id_recorrido", "fecha_origen", "fecha_destino",
                  "id_estacion_origen", "id_estacion_destino", "id_usuario"]
        nulos_clave += int(chunk[claves].isna().any(axis=1).sum())
        destino_antes += int((chunk["fecha_destino"] < chunk["fecha_origen"]).sum())
        fuera_de_anio += int((chunk["fecha_origen"].dt.year != anio).sum())
        sin_estacion += int((~chunk["id_estacion_origen"].isin(ids_estaciones)
                             | ~chunk["id_estacion_destino"].isin(ids_estaciones)).sum())
        duracion_invalida += int((~chunk["duracion_valida"]).sum())
        a_no_operativas += int((chunk["id_estacion_origen"].isin(ids_no_operativas)
                                | chunk["id_estacion_destino"].isin(ids_no_operativas)).sum())
        por_mes = por_mes.add(chunk["fecha_origen"].dt.month.value_counts(), fill_value=0)

    meses_bajos = sorted(int(m) for m in range(1, 13)
                         if por_mes.get(m, 0) < VIAJES_MINIMOS_POR_MES)
    return [
        Resultado("viajes: id_recorrido único", duplicados == 0, f"{duplicados} duplicados"),
        Resultado("viajes: claves sin nulos", nulos_clave == 0, f"{nulos_clave} filas con nulos"),
        Resultado("viajes: destino posterior al origen", destino_antes == 0, f"{destino_antes} filas"),
        Resultado(f"viajes: fechas dentro de {anio}", fuera_de_anio == 0, f"{fuera_de_anio} filas"),
        Resultado("viajes: estaciones existen en la tabla de estaciones", sin_estacion == 0,
                  f"{sin_estacion} filas"),
        Resultado("viajes: los 12 meses con volumen esperado", not meses_bajos,
                  f"meses bajo {VIAJES_MINIMOS_POR_MES:,}: {meses_bajos or 'ninguno'}"),
        Resultado("viajes: duración fuera de 1 s - 24 h (marcadas con flag)", True,
                  f"{duracion_invalida} filas", critica=False),
        Resultado("viajes: desde o hacia estaciones no operativas", a_no_operativas == 0,
                  f"{a_no_operativas} filas (excluir en el análisis)", critica=False),
        Resultado("viajes: total de filas", filas > 0, f"{filas:,}", critica=False),
    ]


def validar_estaciones(anio: int) -> tuple[list[Resultado], set, set]:
    df = pd.read_csv(PROCESSED_DIR / f"estaciones_{anio}.csv")
    operativas = df[df["es_operativa"]]
    incompletas = operativas[["nombre", "lat", "lon"]].isna().any(axis=1)
    fuera = ~operativas["lat"].between(*LAT_CABA) | ~operativas["lon"].between(*LON_CABA)
    no_operativas = df.loc[~df["es_operativa"], "nombre"].tolist()
    return [
        Resultado("estaciones: id único", df["id_estacion"].is_unique,
                  f"{df['id_estacion'].duplicated().sum()} duplicados"),
        Resultado("estaciones operativas: nombre y coordenadas completos", not incompletas.any(),
                  f"{int(incompletas.sum())} filas incompletas"),
        Resultado("estaciones operativas: coordenadas dentro de CABA", not fuera.any(),
                  f"{int(fuera.sum())} fuera del rango"),
        Resultado("estaciones no operativas (depósitos, sin ubicación)", not no_operativas,
                  f"{len(no_operativas)}: {no_operativas}", critica=False),
    ], set(df["id_estacion"]), set(df.loc[~df["es_operativa"], "id_estacion"])


def validar_usuarios(anio: int) -> list[Resultado]:
    df = pd.read_csv(PROCESSED_DIR / f"usuarios_{anio}.csv", parse_dates=["fecha_alta"])
    fuera_de_anio = int((df["fecha_alta"].dt.year != anio).sum())
    return [
        Resultado("usuarios: id único", df["id_usuario"].is_unique,
                  f"{df['id_usuario'].duplicated().sum()} duplicados"),
        Resultado(f"usuarios: alta dentro de {anio}", fuera_de_anio == 0, f"{fuera_de_anio} filas"),
        Resultado("usuarios: edad nula (inválida en origen)", True,
                  f"{int(df['edad'].isna().sum())} filas", critica=False),
    ]


def validar_externos(anio: int) -> list[Resultado]:
    clima = pd.read_csv(PROCESSED_DIR / f"clima_{anio}.csv", parse_dates=["fecha"])
    dias = pd.date_range(f"{anio}-01-01", f"{anio}-12-31")
    faltantes = len(dias.difference(clima["fecha"]))
    feriados = pd.read_csv(PROCESSED_DIR / f"feriados_{anio}.csv", parse_dates=["fecha"])
    return [
        Resultado("clima: un registro por cada día del año", faltantes == 0,
                  f"{faltantes} días faltantes"),
        Resultado("clima: precipitación sin nulos ni negativos",
                  bool(clima["precipitacion_mm"].ge(0).all()),
                  f"{int((~clima['precipitacion_mm'].ge(0)).sum())} filas"),
        Resultado(f"feriados: fechas dentro de {anio}", bool((feriados["fecha"].dt.year == anio).all()),
                  f"{len(feriados)} feriados"),
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description="Validación de datos limpios de Ecobici.")
    parser.add_argument("--anio", type=int, default=2025)
    args = parser.parse_args()

    resultados, ids_estaciones, ids_no_operativas = validar_estaciones(args.anio)
    resultados += validar_viajes(args.anio, ids_estaciones, ids_no_operativas)
    resultados += validar_usuarios(args.anio)
    resultados += validar_externos(args.anio)

    for r in resultados:
        estado = "OK  " if r.ok else ("FAIL" if r.critica else "WARN")
        nivel = logging.INFO if r.ok else (logging.ERROR if r.critica else logging.WARNING)
        log.log(nivel, "[%s] %s: %s", estado, r.regla, r.detalle)

    fallas = [r for r in resultados if r.critica and not r.ok]
    if fallas:
        log.error("%s regla(s) crítica(s) fallaron. No cargar estos datos.", len(fallas))
        sys.exit(1)
    log.info("Todas las reglas críticas pasaron.")


if __name__ == "__main__":
    main()
