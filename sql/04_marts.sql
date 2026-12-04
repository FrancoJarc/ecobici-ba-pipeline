-- Tablas agregadas ("marts") para el dashboard.
-- Tableau Public (web) no se conecta a PostgreSQL: solo acepta archivos. Por eso el
-- dashboard no lee los 3 millones de viajes, sino estas vistas ya agregadas, que
-- src/export_dashboard.py exporta a CSV. Cada vista responde a una pregunta de negocio.

-- P1. Balance neto por estación y franja horaria, en días hábiles.
CREATE OR REPLACE VIEW mart_balance_estacion AS
WITH dias_habiles AS (
    SELECT fecha FROM vw_calendario WHERE tipo_dia = 'habil'
),
movimientos AS (
    SELECT id_estacion_origen AS id_estacion, fecha_origen::date AS fecha,
           franja_horaria(fecha_origen) AS franja, -1 AS delta
    FROM vw_viajes_analisis
    UNION ALL
    SELECT id_estacion_destino, fecha_destino::date, franja_horaria(fecha_destino), 1
    FROM vw_viajes_analisis
),
balance_dia AS (
    SELECT m.id_estacion, m.fecha, m.franja,
           SUM(m.delta) AS neto, COUNT(*) FILTER (WHERE m.delta = -1) AS salidas
    FROM movimientos m
    JOIN dias_habiles USING (fecha)
    GROUP BY 1, 2, 3
),
grilla AS (
    SELECT e.id_estacion, d.fecha, f.franja
    FROM estaciones e
    CROSS JOIN dias_habiles d
    CROSS JOIN (VALUES ('1_madrugada'), ('2_pico_manana'), ('3_mediodia'),
                       ('4_pico_tarde'), ('5_noche')) AS f (franja)
    WHERE e.es_operativa
)
SELECT g.id_estacion, e.nombre AS estacion, e.lat, e.lon, g.franja,
       ROUND(AVG(COALESCE(b.neto, 0)), 1)                       AS neto_promedio_dia,
       ROUND(AVG(COALESCE(b.salidas, 0)), 1)                    AS salidas_promedio_dia,
       ROUND(100.0 * AVG((COALESCE(b.neto, 0) < 0)::int), 0)     AS pct_dias_se_vacia,
       ROUND(100.0 * AVG((COALESCE(b.neto, 0) > 0)::int), 0)     AS pct_dias_se_llena
FROM grilla g
JOIN estaciones e USING (id_estacion)
LEFT JOIN balance_dia b USING (id_estacion, fecha, franja)
GROUP BY g.id_estacion, e.nombre, e.lat, e.lon, g.franja;

-- P2. Un registro por día: viajes, tipo de día y clima.
CREATE OR REPLACE VIEW mart_demanda_diaria AS
WITH viajes_dia AS (
    SELECT fecha_origen::date AS fecha, COUNT(*) AS viajes,
           ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY duracion_s)::numeric / 60, 1) AS duracion_mediana_min
    FROM vw_viajes_analisis
    GROUP BY 1
)
SELECT c.fecha, c.dia_semana, c.tipo_dia, f.nombre AS feriado,
       c.temp_max, c.temp_min, c.precipitacion_mm, c.condicion,
       COALESCE(v.viajes, 0) AS viajes, v.duracion_mediana_min
FROM vw_calendario c
LEFT JOIN viajes_dia v USING (fecha)
LEFT JOIN feriados f USING (fecha);

-- P2. Viajes promedio por hora según tipo de día.
CREATE OR REPLACE VIEW mart_demanda_hora AS
WITH viajes_hora AS (
    SELECT fecha_origen::date AS fecha, EXTRACT(HOUR FROM fecha_origen)::int AS hora, COUNT(*) AS viajes
    FROM vw_viajes_analisis
    GROUP BY 1, 2
)
SELECT c.tipo_dia, h.hora,
       ROUND(SUM(COALESCE(v.viajes, 0))::numeric / COUNT(DISTINCT c.fecha), 0) AS viajes_promedio
FROM vw_calendario c
CROSS JOIN generate_series(0, 23) AS h (hora)
LEFT JOIN viajes_hora v ON v.fecha = c.fecha AND v.hora = h.hora
GROUP BY 1, 2;

-- P3. Matriz de cohortes: % de usuarios de cada mes de alta activos N meses después.
CREATE OR REPLACE VIEW mart_cohortes AS
WITH actividad AS (
    SELECT DISTINCT v.id_usuario, DATE_TRUNC('month', v.fecha_origen)::date AS mes
    FROM viajes v
    JOIN usuarios u USING (id_usuario)
),
base AS (
    SELECT id_usuario, DATE_TRUNC('month', fecha_alta)::date AS cohorte,
           CASE WHEN tiene_dni THEN 'con DNI' ELSE 'sin DNI' END AS dni
    FROM usuarios
),
altas AS (
    SELECT cohorte, dni, COUNT(*) AS altas FROM base GROUP BY 1, 2
),
activos AS (
    SELECT b.cohorte, b.dni,
           ((EXTRACT(YEAR FROM a.mes) - EXTRACT(YEAR FROM b.cohorte)) * 12
             + EXTRACT(MONTH FROM a.mes) - EXTRACT(MONTH FROM b.cohorte))::int AS mes_desde_alta,
           COUNT(DISTINCT b.id_usuario) AS usuarios_activos
    FROM base b
    JOIN actividad a ON a.id_usuario = b.id_usuario AND a.mes >= b.cohorte
    GROUP BY 1, 2, 3
)
SELECT a.cohorte, a.dni, a.mes_desde_alta, al.altas, a.usuarios_activos,
       ROUND(100.0 * a.usuarios_activos / al.altas, 1) AS pct_activos
FROM activos a
JOIN altas al USING (cohorte, dni);

-- P4. Uso de cada estación operativa.
CREATE OR REPLACE VIEW mart_estaciones_uso AS
WITH movimientos AS (
    SELECT id_estacion_origen AS id_estacion, fecha_origen::date AS fecha, 1 AS salida FROM vw_viajes_analisis
    UNION ALL
    SELECT id_estacion_destino, fecha_destino::date, 0 FROM vw_viajes_analisis
)
SELECT e.id_estacion, e.nombre AS estacion, e.lat, e.lon,
       COUNT(*)                                                             AS movimientos,
       SUM(m.salida)                                                        AS salidas,
       ROUND(COUNT(*)::numeric / (MAX(m.fecha) - MIN(m.fecha) + 1), 1)      AS movimientos_por_dia,
       MIN(m.fecha)                                                         AS primer_movimiento,
       MAX(m.fecha)                                                         AS ultimo_movimiento
FROM estaciones e
JOIN movimientos m USING (id_estacion)
WHERE e.es_operativa
GROUP BY e.id_estacion, e.nombre, e.lat, e.lon;

-- P4. Los 100 pares origen-destino con más viajes, con coordenadas para dibujar el trayecto.
CREATE OR REPLACE VIEW mart_corredores AS
SELECT eo.nombre AS origen, eo.lat AS lat_origen, eo.lon AS lon_origen,
       ed.nombre AS destino, ed.lat AS lat_destino, ed.lon AS lon_destino,
       COUNT(*)                                                             AS viajes,
       ROUND(AVG(v.duracion_s) / 60.0, 1)                                   AS duracion_promedio_min,
       ROUND(100.0 * COUNT(*) FILTER (WHERE EXTRACT(ISODOW FROM v.fecha_origen) < 6) / COUNT(*), 0)
                                                                            AS pct_dias_habiles
FROM vw_viajes_analisis v
JOIN estaciones eo ON eo.id_estacion = v.id_estacion_origen
JOIN estaciones ed ON ed.id_estacion = v.id_estacion_destino
WHERE NOT v.es_ida_vuelta
GROUP BY eo.nombre, eo.lat, eo.lon, ed.nombre, ed.lat, ed.lon
ORDER BY viajes DESC
LIMIT 100;
