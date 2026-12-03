"""Perfilado de los archivos crudos (etapa 1: entender los datos).

Uso:
    python -m src.profile_raw --anio 2025

Lee el CSV de recorridos por partes (chunks) para no cargar ~800 MB en memoria
y reporta volumen, cobertura temporal, nulos y anomalías. Los resultados se
documentan en docs/calidad_de_datos.md.
"""

import argparse
import json

import pandas as pd

from src.config import RAW_DIR

CHUNK_FILAS = 400_000
FORMATO_FECHA = "%Y-%m-%d %H:%M:%S"
SUFIJO_ID = "BAEcobici"


def perfilar_recorridos(ruta) -> dict:
    filas = 0
    nulos = None
    viajes_por_mes = pd.Series(dtype="int64")
    ids_recorrido, usuarios = set(), set()
    nombres_por_estacion: dict[str, set] = {}
    stats = {"duplicados_id": 0, "duracion_con_separador_miles": 0, "duracion_mayor_24h": 0,
             "destino_antes_origen": 0,
             "mismo_origen_destino": 0, "fechas_invalidas": 0}
    fecha_min, fecha_max = None, None

    for chunk in pd.read_csv(ruta, chunksize=CHUNK_FILAS, dtype=str):
        filas += len(chunk)
        n = chunk.isna().sum()
        nulos = n if nulos is None else nulos + n

        origen = pd.to_datetime(chunk["fecha_origen_recorrido"], format=FORMATO_FECHA, errors="coerce")
        destino = pd.to_datetime(chunk["fecha_destino_recorrido"], format=FORMATO_FECHA, errors="coerce")
        stats["fechas_invalidas"] += int(origen.isna().sum())
        stats["destino_antes_origen"] += int((destino < origen).sum())
        viajes_por_mes = viajes_por_mes.add(origen.dt.to_period("M").astype(str).value_counts(), fill_value=0)
        fecha_min = origen.min() if fecha_min is None else min(fecha_min, origen.min())
        fecha_max = origen.max() if fecha_max is None else max(fecha_max, origen.max())

        # La duración viene como texto y los valores >= 1000 traen separador de miles ("3,108").
        # Un to_numeric directo los convierte en NaN y descarta casi la mitad de los viajes.
        duracion_txt = chunk["duracion_recorrido"]
        stats["duracion_con_separador_miles"] += int(duracion_txt.str.contains(",", regex=False).sum())
        duracion = pd.to_numeric(duracion_txt.str.replace(",", "", regex=False), errors="coerce")
        stats["duracion_mayor_24h"] += int((duracion > 86_400).sum())

        ids = chunk["Id_recorrido"]
        stats["duplicados_id"] += int(ids.duplicated().sum() + ids.isin(ids_recorrido).sum())
        ids_recorrido.update(ids)

        stats["mismo_origen_destino"] += int((chunk["id_estacion_origen"] == chunk["id_estacion_destino"]).sum())
        for id_est, nombre in zip(chunk["id_estacion_origen"], chunk["nombre_estacion_origen"]):
            nombres_por_estacion.setdefault(id_est, set()).add(nombre)
        usuarios.update(chunk["id_usuario"].str.removesuffix(SUFIJO_ID))

    return {
        "filas": filas,
        "desde": str(fecha_min),
        "hasta": str(fecha_max),
        "viajes_por_mes": {k: int(v) for k, v in viajes_por_mes.sort_index().items()},
        "nulos": {k: int(v) for k, v in nulos.items() if v > 0},
        "estaciones": len(nombres_por_estacion),
        "estaciones_con_varios_nombres": sum(len(v) > 1 for v in nombres_por_estacion.values()),
        "usuarios_distintos": len(usuarios),
        **stats,
    }, usuarios


def perfilar_usuarios(ruta, usuarios_con_viajes: set) -> dict:
    df = pd.read_csv(ruta, dtype=str)
    ids = set(df["ID Cliente"])
    edad = pd.to_numeric(df["edad_usuario"], errors="coerce")
    con_viajes = ids & usuarios_con_viajes
    return {
        "filas": len(df),
        "duplicados_id": int(df["ID Cliente"].duplicated().sum()),
        "fecha_alta_min": df["fecha_alta"].min(),
        "fecha_alta_max": df["fecha_alta"].max(),
        "edad_fuera_15_90": int(((edad < 15) | (edad > 90)).sum()),
        "edad_no_numerica": int(edad.isna().sum()),
        "altas_con_viajes_pct": round(len(con_viajes) / len(ids) * 100, 1),
        "viajeros_cubiertos_pct": round(len(con_viajes) / len(usuarios_con_viajes) * 100, 1),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Perfilado de datos crudos de Ecobici.")
    parser.add_argument("--anio", type=int, default=2025)
    args = parser.parse_args()

    recorridos, usuarios_con_viajes = perfilar_recorridos(RAW_DIR / f"recorridos_{args.anio}.csv")
    usuarios = perfilar_usuarios(RAW_DIR / f"usuarios_{args.anio}.csv", usuarios_con_viajes)
    print(json.dumps({"recorridos": recorridos, "usuarios": usuarios}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
