"""Extracción: descarga los archivos fuente de Ecobici a data/raw.

Uso:
    python -m src.extract --anio 2025
    python -m src.extract --anio 2025 --forzar   # vuelve a descargar

Diseño:
- Idempotente: si el archivo final ya existe, no se descarga de nuevo.
- Descarga en streaming a un archivo temporal y recién al terminar lo renombra,
  para que un corte de red no deje un archivo a medias con el nombre final.
- Los nombres de salida se normalizan (recorridos_AAAA.csv, usuarios_AAAA.csv)
  porque el ZIP oficial trae un CSV con nombre genérico (p. ej. Trips.csv).
"""

import argparse
import csv
import json
import logging
import shutil
import subprocess
import zipfile
from pathlib import Path

import requests

from src.config import CLIMA_URL, FERIADOS_URL, FUENTES, RAW_DIR

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
log = logging.getLogger("extract")

CHUNK_BYTES = 1024 * 1024  # 1 MB
TIMEOUT_S = 60
REINTENTOS = 3
# En algunas pruebas el CDN de la Ciudad cortó el handshake TLS de requests (OpenSSL)
# mientras curl, con el TLS del sistema operativo, respondía bien; en otras requests
# funcionó. Por eso se intenta primero con requests y, si la conexión se corta, con curl.
CURL = shutil.which("curl")


def _descargar_requests(url: str, temporal: Path) -> None:
    with requests.get(url, stream=True, timeout=TIMEOUT_S) as resp:
        resp.raise_for_status()
        with open(temporal, "wb") as f:
            for chunk in resp.iter_content(chunk_size=CHUNK_BYTES):
                f.write(chunk)


def _descargar_curl(url: str, temporal: Path) -> None:
    subprocess.run(
        [CURL, "--fail", "--location", "--silent", "--show-error",
         "--retry", str(REINTENTOS), "--output", str(temporal), url],
        check=True,
    )


def descargar(url: str, destino: Path) -> Path:
    """Descarga `url` en `destino` de forma atómica (temporal + rename)."""
    temporal = destino.with_suffix(destino.suffix + ".part")
    log.info("Descargando %s", url)
    metodo = "requests"
    try:
        _descargar_requests(url, temporal)
    except requests.ConnectionError as e:
        temporal.unlink(missing_ok=True)
        if CURL is None:
            raise RuntimeError("requests no pudo conectar y curl no está instalado") from e
        log.warning("requests no pudo conectar (%s). Se reintenta con curl.", type(e).__name__)
        metodo = "curl"
        try:
            _descargar_curl(url, temporal)
        except subprocess.CalledProcessError:
            temporal.unlink(missing_ok=True)
            raise
    temporal.replace(destino)
    log.info("Guardado %s (%.1f MB, vía %s)", destino.name, destino.stat().st_size / 1024**2, metodo)
    return destino


def extraer_csv_de_zip(zip_path: Path, destino: Path) -> Path:
    """Extrae el único CSV del ZIP con el nombre `destino`."""
    with zipfile.ZipFile(zip_path) as zf:
        csvs = [n for n in zf.namelist() if n.lower().endswith(".csv")]
        if len(csvs) != 1:
            raise ValueError(f"Se esperaba 1 CSV en {zip_path.name}, se encontraron: {csvs}")
        with zf.open(csvs[0]) as origen, open(destino, "wb") as salida:
            shutil.copyfileobj(origen, salida)
    log.info("Extraído %s -> %s", csvs[0], destino.name)
    return destino


def extraer_anio(anio: int, forzar: bool = False) -> dict[str, Path]:
    if anio not in FUENTES:
        raise ValueError(f"Año {anio} no configurado en src/config.py")
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    fuentes = FUENTES[anio]
    salidas = {}

    # Recorridos: viene comprimido.
    recorridos = RAW_DIR / f"recorridos_{anio}.csv"
    if recorridos.exists() and not forzar:
        log.info("Ya existe %s, se omite (usar --forzar para reemplazar)", recorridos.name)
    else:
        zip_path = descargar(fuentes["recorridos"], RAW_DIR / f"recorridos_{anio}.zip")
        extraer_csv_de_zip(zip_path, recorridos)
        zip_path.unlink()
    salidas["recorridos"] = recorridos

    # Usuarios: CSV directo.
    usuarios = RAW_DIR / f"usuarios_{anio}.csv"
    if usuarios.exists() and not forzar:
        log.info("Ya existe %s, se omite (usar --forzar para reemplazar)", usuarios.name)
    else:
        descargar(fuentes["usuarios"], usuarios)
    salidas["usuarios"] = usuarios

    salidas["clima"] = extraer_json_a_csv(
        CLIMA_URL.format(anio=anio), RAW_DIR / f"clima_{anio}.csv", _filas_clima, forzar)
    salidas["feriados"] = extraer_json_a_csv(
        FERIADOS_URL.format(anio=anio), RAW_DIR / f"feriados_{anio}.csv", _filas_feriados, forzar)
    return salidas


def _filas_clima(datos: dict) -> list[dict]:
    d = datos["daily"]
    return [
        {"fecha": f, "temp_max": tmax, "temp_min": tmin, "precipitacion_mm": lluvia}
        for f, tmax, tmin, lluvia in zip(
            d["time"], d["temperature_2m_max"], d["temperature_2m_min"], d["precipitation_sum"])
    ]


def _filas_feriados(datos: list) -> list[dict]:
    return [{"fecha": f["fecha"], "tipo": f["tipo"], "nombre": f["nombre"]} for f in datos]


def extraer_json_a_csv(url: str, destino: Path, a_filas, forzar: bool) -> Path:
    """Descarga una API JSON y la guarda como CSV plano."""
    if destino.exists() and not forzar:
        log.info("Ya existe %s, se omite (usar --forzar para reemplazar)", destino.name)
        return destino
    json_path = descargar(url, destino.with_suffix(".json"))
    filas = a_filas(json.loads(json_path.read_text(encoding="utf-8")))
    with open(destino, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(filas[0]))
        writer.writeheader()
        writer.writerows(filas)
    json_path.unlink()
    log.info("Convertido a %s (%s filas)", destino.name, len(filas))
    return destino


def main() -> None:
    parser = argparse.ArgumentParser(description="Descarga los datos fuente de Ecobici.")
    parser.add_argument("--anio", type=int, default=2025)
    parser.add_argument("--forzar", action="store_true", help="Descargar aunque ya exista")
    args = parser.parse_args()
    extraer_anio(args.anio, forzar=args.forzar)


if __name__ == "__main__":
    main()
