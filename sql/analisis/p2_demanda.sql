-- P2. ¿Cómo varía la demanda según hora, día, feriados y clima?
-- Tres consultas: (a) perfil horario por tipo de día, (b) efecto de la lluvia y
-- (c) efecto de la temperatura. En (b) y (c) se compara contra días del mismo mes
-- para no confundir el efecto del clima con la estacionalidad.

-- (a) Viajes promedio por hora según tipo de día.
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
GROUP BY 1, 2
ORDER BY 1, 2;

-- (b) Efecto de la lluvia en días hábiles: viajes de cada día contra el promedio de
-- los días hábiles secos del mismo mes.
WITH viajes_dia AS (
    SELECT fecha_origen::date AS fecha, COUNT(*) AS viajes
    FROM vw_viajes_analisis
    GROUP BY 1
),
dias AS (
    SELECT c.*, DATE_TRUNC('month', c.fecha) AS mes, COALESCE(v.viajes, 0) AS viajes
    FROM vw_calendario c
    LEFT JOIN viajes_dia v USING (fecha)
    WHERE c.tipo_dia = 'habil'
),
base_mes AS (
    SELECT mes, AVG(viajes) AS viajes_seco_mes
    FROM dias
    WHERE condicion = 'seco'
    GROUP BY mes
)
SELECT d.condicion,
       COUNT(*)                                                           AS dias,
       ROUND(AVG(d.viajes), 0)                                            AS viajes_promedio,
       ROUND(100 * (AVG(d.viajes / b.viajes_seco_mes) - 1), 1)            AS variacion_vs_seco_pct
FROM dias d
JOIN base_mes b USING (mes)
GROUP BY d.condicion
ORDER BY variacion_vs_seco_pct DESC;

-- (c) Temperatura: días hábiles secos agrupados por temperatura máxima.
WITH viajes_dia AS (
    SELECT fecha_origen::date AS fecha, COUNT(*) AS viajes
    FROM vw_viajes_analisis
    GROUP BY 1
)
SELECT CASE
           WHEN c.temp_max < 15 THEN '1. < 15 °C'
           WHEN c.temp_max < 22 THEN '2. 15-22 °C'
           WHEN c.temp_max < 28 THEN '3. 22-28 °C'
           WHEN c.temp_max < 33 THEN '4. 28-33 °C'
           ELSE                      '5. >= 33 °C'
       END                       AS temp_maxima,
       COUNT(*)                  AS dias,
       ROUND(AVG(v.viajes), 0)   AS viajes_promedio
FROM vw_calendario c
JOIN viajes_dia v USING (fecha)
WHERE c.tipo_dia = 'habil' AND c.condicion = 'seco'
GROUP BY 1
ORDER BY 1;
