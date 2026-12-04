# Dashboard

Publicado en [Tableau Public](https://public.tableau.com/app/profile/franco.jarc/viz/ecobici_17964059856840/Dndefaltanbicisycundo).

Tableau Public (web) no se conecta a bases de datos: solo acepta archivos. El dashboard se
alimenta de seis tablas agregadas, definidas como vistas en
[`sql/04_marts.sql`](../sql/04_marts.sql) y exportadas a [`data/`](data/) con
`python -m src.export_dashboard`. Cada una responde a una pregunta de negocio y tiene entre 72 y
2.015 filas, en lugar de los 3 millones de viajes.

| Archivo | Grano | Pregunta |
|---------|-------|----------|
| `balance_estacion.csv` | estación × franja horaria (días hábiles) | P1 · Rebalanceo |
| `demanda_diaria.csv` | día, con tipo de día y clima | P2 · Demanda |
| `demanda_hora.csv` | tipo de día × hora | P2 · Demanda |
| `cohortes.csv` | mes de alta × DNI × meses desde el alta | P3 · Retención |
| `estaciones_uso.csv` | estación, con coordenadas | P4 · Red |
| `corredores.csv` | par origen-destino (100 más frecuentes) | P4 · Red |

## Vistas

**¿Dónde faltan bicis y cuándo?**
- Mapa de estaciones coloreado por balance neto (naranja: se vacía; azul: se llena), filtrable por franja horaria.
- Las 10 estaciones con mayor desbalance en la franja elegida, en cualquiera de los dos sentidos.
- Viajes promedio por hora en días hábiles, fines de semana y feriados.

**¿Qué mueve la demanda y quién se queda?**
- Viajes diarios de 2025 junto a la precipitación.
- Viajes por día hábil según la temperatura máxima, coloreados por condición de lluvia.
- Matriz de cohortes: porcentaje de usuarios activos en cada mes posterior al alta, filtrable con o sin DNI.
