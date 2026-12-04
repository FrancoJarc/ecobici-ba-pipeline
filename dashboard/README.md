# Dashboard en Tableau Public

Tableau Public (web) no se conecta a PostgreSQL: solo acepta archivos CSV o Excel de hasta 1 GB.
Por eso el dashboard no usa los 3 millones de viajes. Usa seis tablas agregadas, definidas como
vistas en [`sql/04_marts.sql`](../sql/04_marts.sql) y exportadas a [`data/`](data/) con
`python -m src.export_dashboard`.

| Archivo | Grano | Pregunta |
|---------|-------|----------|
| `balance_estacion.csv` | estación × franja horaria | P1 |
| `demanda_diaria.csv` | día | P2 |
| `demanda_hora.csv` | tipo de día × hora | P2 |
| `cohortes.csv` | mes de alta × DNI × meses desde el alta | P3 |
| `estaciones_uso.csv` | estación | P4 |
| `corredores.csv` | par origen-destino (top 100) | P4 |

## Diseño

Dos dashboards de 1200 × 800 px, cada uno con una pregunta central en el título.

### 1. "¿Dónde faltan bicis y cuándo?" (operación)

```
┌──────────────────────────────────────────────────────────────────┐
│ KPI: viajes 2025 │ viajes por día hábil │ caída con lluvia fuerte│
├───────────────────────────────────┬──────────────────────────────┤
│                                   │ Top 10 estaciones que se     │
│  Mapa: estaciones coloreadas      │ vacían (barras, rojo)        │
│  por balance neto (rojo = se      ├──────────────────────────────┤
│  vacía, azul = se llena)          │ Top 10 que se llenan         │
│  Filtro: franja horaria           │ (barras, azul)               │
├───────────────────────────────────┴──────────────────────────────┤
│ Viajes promedio por hora: hábil vs. fin de semana vs. feriado    │
└──────────────────────────────────────────────────────────────────┘
```

### 2. "¿Qué mueve la demanda y quién se queda?" (demanda y usuarios)

```
┌──────────────────────────────────────────────────────────────────┐
│ Viajes por día (línea) con precipitación (barras) – 2025        │
├───────────────────────────────┬──────────────────────────────────┤
│ Viajes por día hábil según    │ Matriz de cohortes: % de         │
│ temperatura máxima (dispersión)│ usuarios activos por mes desde   │
│                               │ el alta. Filtro: con / sin DNI   │
└───────────────────────────────┴──────────────────────────────────┘
```

## Paso a paso

**Antes de empezar:** en Tableau Public, *Crear → Web Authoring*. Cada CSV se sube como una
fuente de datos separada (*Datos → Nueva fuente de datos → Subir desde la computadora*).
Revisá que las columnas numéricas (`lat`, `neto_promedio_dia`, etc.) aparezcan como números
(`#`). Si figuran como texto, cambiá su tipo con clic derecho → *Cambiar tipo de datos → Número
decimal*.

### Hoja "Mapa balance" (`balance_estacion.csv`)

1. Arrastrá `Lon` a Columnas y `Lat` a Filas. Clic derecho en cada una → *Dimensión*, para que
   dibuje un punto por estación y no un promedio.
2. Tipo de marca: *Círculo*. `Neto Promedio Dia` a *Color*: elegí la paleta divergente
   *Rojo-Azul* y centrala en 0 (*Editar colores → Avanzado → Centro: 0*).
3. `Salidas Promedio Dia` a *Tamaño*. `Estacion`, `Pct Dias Se Vacia` y `Pct Dias Se Llena` a
   *Información sobre herramientas*.
4. `Franja` a *Filtros* y mostralo como lista de selección única, con `2_pico_manana` por defecto.

### Hojas "Top se vacían" y "Top se llenan" (`balance_estacion.csv`)

1. `Estacion` a Filas y `Neto Promedio Dia` a Columnas (promedio).
2. Filtro `Franja` (usá el mismo de la hoja del mapa: *Aplicar a hojas de trabajo → Todas las que
   usan esta fuente*).
3. Filtro de `Estacion` → *Superior* → las 10 últimas por `Neto Promedio Dia` (se vacían) o las 10
   primeras (se llenan). Ordená las barras.

### Hoja "Perfil horario" (`demanda_hora.csv`)

`Hora` (dimensión continua) a Columnas, `Viajes Promedio` a Filas, `Tipo Dia` a *Color*.
Marca *Línea*.

### Hoja "Demanda y lluvia" (`demanda_diaria.csv`)

1. `Fecha` (día exacto, continuo) a Columnas. `Viajes` y `Precipitacion Mm` a Filas.
2. *Eje doble* sobre `Precipitacion Mm`: marca *Barra* para la lluvia y *Línea* para los viajes.
3. `Tipo Dia` a *Color* en la línea, o un filtro solo con `habil` para ver el efecto limpio.

### Hoja "Temperatura" (`demanda_diaria.csv`)

`Temp Max` a Columnas y `Viajes` a Filas, los dos como dimensión. Filtros: `Tipo Dia = habil` y
`Condicion = seco`. Agregá una línea de tendencia (*Análisis → Línea de tendencia → Polinómica*,
grado 2): la curva en U invertida es el hallazgo.

### Hoja "Cohortes" (`cohortes.csv`)

1. `Cohorte` (mes, discreto) a Filas, `Mes Desde Alta` (dimensión discreta) a Columnas.
2. Marca *Cuadrado*. `Pct Activos` a *Color* (secuencial) y a *Texto*.
3. Filtro `Dni` con una sola opción, `con DNI` por defecto.
4. Filtro `Mes Desde Alta` ≥ 1: el mes 0 (activación) distorsiona la escala de color.

### KPIs (`demanda_diaria.csv`)

Tres hojas de texto, cada una con un cálculo:

- Viajes 2025: `SUM([Viajes])`.
- Viajes por día hábil: `AVG(IF [Tipo Dia] = "habil" THEN [Viajes] END)`.
- Caída con lluvia fuerte: −45 %. Viene de [`sql/analisis/p2_demanda.sql`](../sql/analisis/p2_demanda.sql)
  (compara contra días secos del mismo mes) y conviene escribirla como texto con su fuente,
  porque reproducirla en Tableau requiere un cálculo de nivel de detalle que no suma claridad.

### Armado

*Nuevo dashboard* → tamaño fijo 1200 × 800 → arrastrá las hojas según el esquema. En el mapa,
*Usar como filtro* para que un clic en una estación resalte su barra. Título de cada dashboard =
la pregunta; subtítulo = el hallazgo en una línea (ver [`docs/hallazgos.md`](../docs/hallazgos.md)).

Al guardar, Tableau Public publica el dashboard. Pegá el enlace en el README principal.
