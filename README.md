# Ecobici BA: pipeline de datos y análisis operativo

Pipeline de datos de punta a punta sobre el sistema de bicicletas públicas de la Ciudad de
Buenos Aires: extracción desde el portal de datos abiertos, limpieza y validación en Python,
modelo y carga en PostgreSQL, análisis en SQL y dashboard en Tableau.

**Datos:** 3,16 millones de viajes de 2025, hechos por 286 mil usuarios en 403 estaciones.

**Dashboard:** [Ecobici BA en Tableau Public](https://public.tableau.com/app/profile/franco.jarc/viz/ecobici_17964059856840/Dndefaltanbicisycundo)

## Problema de negocio

El área que opera Ecobici tiene recursos limitados (camiones de redistribución, mantenimiento y
acciones de captación) y necesita decidir dónde y cuándo asignarlos. El proyecto responde:

1. **Rebalanceo:** ¿qué estaciones pierden o acumulan bicis de forma sistemática, y en qué franjas horarias?
2. **Demanda:** ¿cómo varía según hora, día, feriados y clima?
3. **Activación y retención:** de los usuarios registrados en 2025, ¿cuántos llegan a viajar y cuántos siguen activos con el tiempo?
4. **Red** (secundaria): ¿qué estaciones tienen uso bajo y qué corredores concentran la demanda?

Detalle de cada pregunta, métricas, alcance y limitaciones: [`docs/problema_de_negocio.md`](docs/problema_de_negocio.md).

## Hallazgos principales

- **Uso laboral:** un día hábil tiene 2,4 veces más viajes que un fin de semana, con el pico a las 17-19 h.
- **Desbalance predecible:** Constitución y Retiro pierden hasta 17 bicis por día en el pico de la
  mañana y Puerto Madero las acumula; a la tarde el flujo se invierte. Pasa en más del 90 % de los días hábiles.
- **La lluvia fuerte (≥ 10 mm) reduce la demanda un 45 %** frente a días secos del mismo mes.
- **Retención baja:** el 70 % de los usuarios nuevos hace un viaje en su primer mes, pero solo el
  10 % sigue activo a los tres meses.

## Recomendaciones

| Hallazgo | Recomendación |
|----------|---------------|
| El desbalance se repite todos los días hábiles en las mismas estaciones | Ruta fija de redistribución antes de las 7 h (Puerto Madero → Constitución y Retiro) y la inversa antes de las 16 h, unas 30 bicis por turno. |
| Con lluvia fuerte, fines de semana e invierno la demanda cae entre 45 % y 60 % | Concentrar en esos momentos el mantenimiento y el retiro de bicis para reparación. |
| La caída de usuarios ocurre entre el primer viaje y el mes siguiente | Acción de activación en la segunda semana tras el alta (recordatorio o beneficio por el segundo y tercer viaje). |
| Los usuarios sin DNI casi no se retienen | Medirlos aparte: mezclarlos con residentes distorsiona la métrica de retención. |

Detalle, cifras y supuestos: [`docs/hallazgos.md`](docs/hallazgos.md).

## Pipeline

```
Portal de datos abiertos BA ─┐
Open-Meteo (clima) ──────────┼─► extract.py ─► clean.py ─► validate.py ─► load.py ─► PostgreSQL
ArgentinaDatos (feriados) ───┘     data/raw/    data/processed/   (reglas)     (COPY)      │
                                                                                            ├─► sql/analisis/   → docs/hallazgos.md
                                                                                            └─► vistas mart_* ─► export_dashboard.py ─► Tableau Public
```

| Paso | Qué hace | Código |
|------|----------|--------|
| Extracción | Descarga viajes, usuarios, clima y feriados; idempotente | [`src/extract.py`](src/extract.py) |
| Perfilado | Detecta problemas de calidad en los archivos crudos | [`src/profile_raw.py`](src/profile_raw.py), [informe](docs/calidad_de_datos.md) |
| Limpieza | Tipos, IDs, duraciones, dimensión de estaciones, flags | [`src/clean.py`](src/clean.py) |
| Validación | Reglas críticas que frenan la carga si fallan | [`src/validate.py`](src/validate.py) |
| Carga | Esquema estrella en PostgreSQL, en una transacción | [`sql/`](sql/), [`src/load.py`](src/load.py) |
| Análisis | Una consulta por pregunta de negocio | [`sql/analisis/`](sql/analisis/) |
| Dashboard | Vistas agregadas exportadas a Tableau Public | [`dashboard/`](dashboard/) |

## Datos

| Fuente | Contenido | Volumen 2025 |
|--------|-----------|--------------|
| [Bicicletas públicas – recorridos](https://data.buenosaires.gob.ar/dataset/bicicletas-publicas) | Un registro por viaje: estaciones de origen y destino, horarios, duración, usuario, modelo de bici, género. | 3.156.182 viajes |
| [Bicicletas públicas – usuarios](https://data.buenosaires.gob.ar/dataset/bicicletas-publicas) | Usuarios dados de alta en el año: edad, género, fecha de alta. | 192.674 usuarios |
| [Open-Meteo](https://open-meteo.com/) (archivo histórico) | Temperatura máxima, mínima y precipitación diarias en el centro de la Ciudad. | 365 días |
| [ArgentinaDatos](https://argentinadatos.com/) | Feriados nacionales. | 20 feriados |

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

## Limpieza y validación

`clean.py` aplica las reglas definidas en el perfilado y genera las tablas de `data/processed/`:

| Tabla | Grano | Contenido |
|-------|-------|-----------|
| `viajes_2025.csv` | un viaje | Claves (recorrido, estaciones, usuario), fechas, duración en segundos, modelo, género y dos flags: `es_ida_vuelta` y `duracion_valida`. |
| `estaciones_2025.csv` | una estación | Nombre, dirección y coordenadas canónicos: el registro más reciente con datos completos. |
| `usuarios_2025.csv` | un usuario | Género, edad (nula si es inválida), fecha y hora de alta, tiene DNI. |
| `clima_2025.csv`, `feriados_2025.csv` | un día | Temperatura y precipitación diarias; feriados nacionales. |

Resultado sobre 2025: 3.156.181 viajes limpios (se descartó 1, sin estación de destino),
404 estaciones y 192.674 usuarios (119 edades inválidas pasadas a nulo). Todas las reglas
críticas de validación pasan.

Decisiones principales:

- **Los atributos de estación salen de la tabla de viajes.** Los viajes solo guardan el ID; nombre y
  coordenadas viven en una única tabla. Así se resuelven los renombres y los nulos
  (7 estaciones con más de un nombre en el año) en un solo lugar.
- **Estaciones no operativas.** Una "estación" (`[Valet] Galpón`) tiene coordenadas 0,0 y solo
  recibe viajes: es un depósito del operador. Se marca `es_operativa = false` y sus 176 viajes
  quedan identificables para excluirlos del análisis.
- **Flags en vez de borrar.** Los viajes de más de 24 h y los de ida y vuelta se conservan
  marcados; el análisis decide si los excluye. Solo se descartan filas que no se pueden usar:
  sin estación de destino, con fechas ilegibles o con IDs inválidos.
- **Procesamiento por chunks** de 400 mil filas, para que el uso de memoria no dependa del tamaño del archivo.

`validate.py` corre reglas críticas (unicidad, claves sin nulos, destino posterior al origen,
fechas dentro del año, integridad referencial con estaciones, los 12 meses con volumen esperado)
y advertencias (duraciones fuera de rango, edades nulas, coordenadas fuera de CABA). Si falla una
regla crítica, termina con código 1 para que nada posterior cargue datos inválidos.

## Modelo y carga en PostgreSQL

Esquema estrella simple:

```
estaciones (id_estacion PK) ◄── viajes.id_estacion_origen
                            ◄── viajes.id_estacion_destino
usuarios   (id_usuario PK)   ··· viajes.id_usuario   (sin FK: solo contiene las altas del año)
clima_diario (fecha PK), feriados (fecha PK)            (contexto por día)
```

- [`sql/01_schema.sql`](sql/01_schema.sql): tablas con claves primarias, foráneas y `CHECK`s que
  repiten en la base las reglas de la validación (fechas coherentes, edad en rango, estaciones
  operativas con ubicación).
- [`sql/02_indices.sql`](sql/02_indices.sql): índices por fecha, estación y usuario, que son
  los cortes de las preguntas de negocio.
- [`sql/03_vistas.sql`](sql/03_vistas.sql): `vw_viajes_analisis`, la base del análisis, que
  excluye viajes con duración inválida y los de estaciones no operativas; `vw_calendario`, con el
  tipo de día (hábil, fin de semana, feriado) y el clima de cada fecha.

`load.py` recrea el esquema y carga las cinco tablas con `COPY` en una única transacción: si algo
falla, la base queda como estaba. Al terminar, compara las filas de cada tabla con las de su CSV.
Las credenciales se leen de `.env`, que no se versiona.

## Dashboard

[Ver en Tableau Public](https://public.tableau.com/app/profile/franco.jarc/viz/ecobici_17964059856840/Dndefaltanbicisycundo). Dos vistas: **¿Dónde faltan bicis y cuándo?** (mapa del
balance neto por estación, ranking de desbalance y viajes por hora) y **¿Qué mueve la demanda y
quién se queda?** (viajes diarios contra lluvia, viajes según temperatura y retención por cohorte).

Tableau Public en el navegador no se conecta a bases de datos, solo a archivos. El dashboard se
alimenta de seis vistas agregadas (`mart_*`, en [`sql/04_marts.sql`](sql/04_marts.sql)) que se
exportan a CSV en [`dashboard/data/`](dashboard/data/). Son de cientos a miles de filas en lugar
de 3 millones, y cada una responde a una pregunta de negocio. Detalle en
[`dashboard/README.md`](dashboard/README.md).

## Estructura del repositorio

```
ecobici-ba-pipeline/
├── data/
│   ├── raw/            # Archivos originales, sin modificar (no versionado)
│   └── processed/      # Datos limpios (no versionado)
├── dashboard/          # CSV agregados que alimentan el dashboard de Tableau Public
├── docs/               # Problema de negocio, calidad de datos y hallazgos
├── sql/                # Esquema, índices, vistas y consultas de análisis
├── src/
│   ├── config.py       # Rutas y URLs de las fuentes
│   ├── extract.py      # Descarga de datos (idempotente)
│   ├── profile_raw.py  # Perfilado de los archivos crudos
│   ├── clean.py        # Limpieza y modelado en tablas
│   ├── validate.py     # Reglas de calidad previas a la carga
│   ├── load.py         # Carga en PostgreSQL
│   └── export_dashboard.py  # Exporta las vistas mart_* a dashboard/data/
├── .env.example        # Variables de entorno necesarias (credenciales de PostgreSQL)
└── requirements.txt
```

## Cómo reproducirlo

Requiere Python 3.10+ y PostgreSQL 14+.

```bash
git clone https://github.com/FrancoJarc/ecobici-ba-pipeline.git
cd ecobici-ba-pipeline
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/Mac: source .venv/bin/activate)
pip install -r requirements.txt

python -m src.extract --anio 2025       # descarga viajes, usuarios, clima y feriados a data/raw/
python -m src.profile_raw --anio 2025   # perfilado de los archivos crudos
python -m src.clean --anio 2025         # genera data/processed/
python -m src.validate --anio 2025      # controles de calidad

copy .env.example .env                  # completar PGPASSWORD (Linux/Mac: cp)
python -m src.load --anio 2025          # crea la base y carga las tablas

psql -d ecobici -f sql/analisis/p1_rebalanceo.sql   # o abrir los .sql en pgAdmin
python -m src.export_dashboard          # CSV agregados para Tableau
```

`extract` descarga con `requests` y, si la conexión se corta, reintenta con `curl`. En las
pruebas, el CDN de la Ciudad cortó de forma intermitente el handshake TLS de Python mientras
`curl` respondía bien. La descarga del pipeline se verificó contra los archivos bajados a mano
desde el portal: son idénticos byte a byte (SHA-256). Si ninguno de los dos
funciona, los archivos se pueden bajar a mano desde el portal y copiar a `data/raw/` con los
nombres `recorridos_2025.csv` y `usuarios_2025.csv`.

`extract` es idempotente: si los archivos ya existen no los vuelve a descargar (`--forzar` para
reemplazarlos). La descarga se hace a un archivo temporal y se renombra al terminar, así un corte
de red no deja un archivo incompleto con el nombre final.

## Limitaciones

- No hay datos de stock por estación: el desbalance se infiere de los flujos de viajes. Indica
  dónde hacen falta bicis, no cuántas faltaron realmente.
- Un solo año: no se puede separar estacionalidad de tendencia.
- El análisis de retención cubre solo a los usuarios dados de alta en 2025.
- El clima es un único punto (centro de la Ciudad) para toda la red, y el efecto de la
  temperatura está mezclado con la estación del año.

## Próximos pasos

- Orquestar el pipeline (por ejemplo, con Airflow) para procesar cada mes nuevo que publica el portal.
- Sumar 2024 para comparar años y separar tendencia de estacionalidad.

## Stack

Python (pandas) · PostgreSQL · SQL · Tableau · Git/GitHub
