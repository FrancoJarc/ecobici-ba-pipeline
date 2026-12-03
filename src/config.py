"""Configuración central del pipeline: rutas y fuentes de datos."""

from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"

# Portal de datos abiertos de la Ciudad de Buenos Aires (dataset "bicicletas-publicas").
# Los nombres de archivo del portal no siguen un patrón único entre años
# (guiones vs. guiones bajos), por eso se definen explícitamente.
BASE_URL = (
    "https://cdn.buenosaires.gob.ar/datosabiertos/datasets/"
    "transporte-y-obras-publicas/bicicletas-publicas"
)

FUENTES = {
    2025: {
        "recorridos": f"{BASE_URL}/recorridos-realizados-2025.zip",
        "usuarios": f"{BASE_URL}/usuarios_ecobici_2025.csv",
    },
}

# Rectángulo que contiene a la Ciudad de Buenos Aires, para validar coordenadas.
LAT_CABA = (-34.75, -34.50)
LON_CABA = (-58.55, -58.30)
