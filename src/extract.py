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
import logging
import shutil
import time
import zipfile
from pathlib import Path

import requests

from src.config import FUENTES, RAW_DIR

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
log = logging.getLogger("extract")

CHUNK_BYTES = 1024 * 1024  # 1 MB
TIMEOUT_S = 60
REINTENTOS = 3
# Con el User-Agent por defecto de requests, el CDN de la Ciudad cortó la conexión
# durante el handshake TLS, mientras que la misma URL descarga bien desde un navegador.
# Se envía un User-Agent de navegador y se reintenta ante cortes de red.
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
    )
}


def descargar(url: str, destino: Path) -> Path:
    """Descarga `url` en `destino` de forma atómica (temporal + rename)."""
    temporal = destino.with_suffix(destino.suffix + ".part")
    for intento in range(1, REINTENTOS + 1):
        try:
            log.info("Descargando %s (intento %s/%s)", url, intento, REINTENTOS)
            with requests.get(url, stream=True, timeout=TIMEOUT_S, headers=HEADERS) as resp:
                resp.raise_for_status()
                with open(temporal, "wb") as f:
                    for chunk in resp.iter_content(chunk_size=CHUNK_BYTES):
                        f.write(chunk)
            break
        except requests.RequestException as e:
            temporal.unlink(missing_ok=True)
            if intento == REINTENTOS:
                raise
            espera = 2 ** intento
            log.warning("Falló la descarga (%s). Reintento en %s s", e, espera)
            time.sleep(espera)
    temporal.replace(destino)
    log.info("Guardado %s (%.1f MB)", destino.name, destino.stat().st_size / 1024**2)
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

    return salidas


def main() -> None:
    parser = argparse.ArgumentParser(description="Descarga los datos fuente de Ecobici.")
    parser.add_argument("--anio", type=int, default=2025)
    parser.add_argument("--forzar", action="store_true", help="Descargar aunque ya exista")
    args = parser.parse_args()
    extraer_anio(args.anio, forzar=args.forzar)


if __name__ == "__main__":
    main()
