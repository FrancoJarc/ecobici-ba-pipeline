# Ecobici BA: pipeline de datos y análisis operativo

Pipeline de datos de punta a punta sobre el sistema de bicicletas públicas de la Ciudad de
Buenos Aires: extracción desde el portal de datos abiertos, limpieza y validación en Python,
modelo y carga en PostgreSQL, análisis en SQL y dashboard en Tableau.

**Datos:** 3,16 millones de viajes de 2025, 286 mil usuarios y 403 estaciones.

## Problema de negocio

El área que opera Ecobici tiene recursos limitados (camiones de redistribución, mantenimiento y
acciones de captación) y necesita decidir dónde y cuándo asignarlos. El proyecto responde:

1. **Rebalanceo:** ¿qué estaciones pierden o acumulan bicis de forma sistemática, y en qué franjas horarias?
2. **Demanda:** ¿cómo varía según hora, día, feriados y clima?
3. **Activación y retención:** de los usuarios registrados en 2025, ¿cuántos llegan a viajar y cuántos siguen activos con el tiempo?
4. **Red** (secundaria): ¿qué estaciones tienen uso bajo y qué corredores concentran la demanda?

Detalle de cada pregunta, métricas, alcance y limitaciones: [`docs/problema_de_negocio.md`](docs/problema_de_negocio.md).

## Estado

| Etapa | Estado |
|-------|--------|
| 0. Problema de negocio y selección de datos | ✅ |
| 1. Entendimiento y perfilado de datos | ✅ [hallazgos](docs/calidad_de_datos.md) |
| 2. Extracción | 🟡 script listo ([`src/extract.py`](src/extract.py)) |
| 3. Limpieza y validación | ⏳ |
| 4. Modelo y carga en PostgreSQL | ⏳ |
| 5. Análisis en SQL | ⏳ |
| 6. Dashboard en Tableau | ⏳ |
| 7. Automatización (opcional) | ⏳ |

## Datos

| Fuente | Contenido | Volumen 2025 |
|--------|-----------|--------------|
| [Bicicletas públicas – recorridos](https://data.buenosaires.gob.ar/dataset/bicicletas-publicas) | Un registro por viaje: estaciones de origen y destino, horarios, duración, usuario, modelo de bici, género. | 3.156.182 viajes |
| [Bicicletas públicas – usuarios](https://data.buenosaires.gob.ar/dataset/bicicletas-publicas) | Usuarios dados de alta en el año: edad, género, fecha de alta. | 192.674 usuarios |
| Clima y feriados (previsto) | Variables externas para explicar la demanda (P2). | — |

### Decisiones sobre los datos

- **Período: 2025 completo.** Es el último año cerrado: tiene un único esquema de columnas y la
  estacionalidad completa. Se verificó que cubre del 01/01 al 31/12 sin meses faltantes.
- **Los datos no se versionan.** El CSV de recorridos pesa 832 MB. El repositorio guarda el
  código que los descarga desde la fuente oficial, no los archivos.
- **La metadata oficial no es confiable:** declara 15 columnas para los recorridos de 2025 y el
  archivo trae 17. El esquema se valida contra el archivo.
- **El archivo de usuarios solo trae las altas del año**: cubre el 49 % de los usuarios que
  viajaron. El análisis de usuarios (P3) se acota a esa población.

## Hallazgos de calidad de datos

Resumen del perfilado (detalle completo en [`docs/calidad_de_datos.md`](docs/calidad_de_datos.md)):

- La duración viene como texto con separador de miles (`"3,108"`) en el 48 % de los viajes: una conversión numérica directa los pierde sin dar error.
- IDs con sufijo de texto (`146BAEcobici`) que impiden el cruce directo con la tabla de usuarios.
- El ID de estación no coincide con el número que aparece en su nombre.
- 398 viajes de más de 24 h (máximo ≈ 23 días).
- 7 estaciones con más de un nombre en el año.
- Edades imposibles en usuarios (−41, 981).
- El 27 % de los usuarios registrados en 2025 no registra viajes en el año.

## Estructura del repositorio

```
ecobici-ba-pipeline/
├── data/
│   ├── raw/            # Archivos originales, sin modificar (no versionado)
│   └── processed/      # Datos limpios (no versionado)
├── docs/               # Problema de negocio y calidad de datos
├── notebooks/          # Exploración
├── sql/                # DDL y consultas de análisis
├── src/
│   ├── config.py       # Rutas y URLs de las fuentes
│   ├── extract.py      # Descarga de datos (idempotente)
│   └── profile_raw.py  # Perfilado de los archivos crudos
├── .env.example        # Variables de entorno necesarias (credenciales de PostgreSQL)
└── requirements.txt
```

## Cómo reproducirlo

Requiere Python 3.10+.

```bash
git clone https://github.com/FrancoJarc/ecobici-ba-pipeline.git
cd ecobici-ba-pipeline
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/Mac: source .venv/bin/activate)
pip install -r requirements.txt

python -m src.extract --anio 2025       # descarga a data/raw/
python -m src.profile_raw --anio 2025   # perfilado de los archivos crudos
```

`extract` es idempotente: si los archivos ya existen no los vuelve a descargar (`--forzar` para
reemplazarlos). La descarga se hace a un archivo temporal y se renombra al terminar, así un corte
de red no deja un archivo incompleto con el nombre final.

## Stack

Python (pandas) · PostgreSQL · SQL · Tableau · Git/GitHub
