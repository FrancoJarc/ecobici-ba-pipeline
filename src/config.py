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

# Fuentes externas para explicar la demanda (pregunta P2).
# Clima diario histórico de Open-Meteo para el centro de la Ciudad (sin API key).
CLIMA_URL = (
    "https://archive-api.open-meteo.com/v1/archive"
    "?latitude=-34.6037&longitude=-58.3816"
    "&start_date={anio}-01-01&end_date={anio}-12-31"
    "&daily=temperature_2m_max,temperature_2m_min,precipitation_sum"
    "&timezone=America%2FArgentina%2FBuenos_Aires"
)
# Feriados nacionales (API comunitaria ArgentinaDatos).
FERIADOS_URL = "https://api.argentinadatos.com/v1/feriados/{anio}"

# Rectángulo que contiene a la Ciudad de Buenos Aires, para validar coordenadas.
LAT_CABA = (-34.75, -34.50)
LON_CABA = (-58.55, -58.30)
