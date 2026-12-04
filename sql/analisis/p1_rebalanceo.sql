-- P1. ¿Qué estaciones pierden o acumulan bicicletas de forma sistemática, y en qué
-- franjas horarias?
--
-- Balance neto = llegadas - salidas. Negativo: la estación se vacía; positivo: se llena.
-- Se mide solo en días hábiles (los fines de semana tienen otro patrón) y se promedia
-- sobre TODOS los días hábiles, incluidos los días sin movimiento (cuentan como 0).
-- "Sistemático" = el signo del balance se repite en la mayoría de los días.

WITH dias_habiles AS (
    SELECT fecha FROM vw_calendario WHERE tipo_dia = 'habil'
),
movimientos AS (
    SELECT id_estacion_origen AS id_estacion, fecha_origen::date AS fecha,
           franja_horaria(fecha_origen) AS franja, -1 AS delta
    FROM vw_viajes_analisis
    UNION ALL
    SELECT id_estacion_destino, fecha_destino::date,
           franja_horaria(fecha_destino), 1
    FROM vw_viajes_analisis
),
balance_dia AS (
    SELECT m.id_estacion, m.fecha, m.franja,
           SUM(m.delta)                          AS neto,
           COUNT(*) FILTER (WHERE m.delta = -1)  AS salidas
    FROM movimientos m
    JOIN dias_habiles d USING (fecha)
    GROUP BY 1, 2, 3
),
grilla AS (  -- estación x día hábil x franja, para no ignorar los días sin movimiento
    SELECT e.id_estacion, d.fecha, f.franja
    FROM estaciones e
    CROSS JOIN dias_habiles d
    CROSS JOIN (VALUES ('1_madrugada'), ('2_pico_manana'), ('3_mediodia'),
                       ('4_pico_tarde'), ('5_noche')) AS f (franja)
    WHERE e.es_operativa
),
resumen AS (
    SELECT g.id_estacion, g.franja,
           ROUND(AVG(COALESCE(b.neto, 0)), 1)                          AS neto_promedio_dia,
           ROUND(AVG(COALESCE(b.salidas, 0)), 1)                       AS salidas_promedio_dia,
           ROUND(100.0 * AVG((COALESCE(b.neto, 0) < 0)::int), 0)        AS pct_dias_se_vacia,
           ROUND(100.0 * AVG((COALESCE(b.neto, 0) > 0)::int), 0)        AS pct_dias_se_llena
    FROM grilla g
    LEFT JOIN balance_dia b USING (id_estacion, fecha, franja)
    GROUP BY 1, 2
)
SELECT r.franja,
       e.nombre                                                       AS estacion,
       r.neto_promedio_dia,
       r.salidas_promedio_dia,
       r.pct_dias_se_vacia,
       r.pct_dias_se_llena,
       RANK() OVER (PARTITION BY r.franja ORDER BY r.neto_promedio_dia)      AS rk_se_vacia,
       RANK() OVER (PARTITION BY r.franja ORDER BY r.neto_promedio_dia DESC) AS rk_se_llena
FROM resumen r
JOIN estaciones e USING (id_estacion)
ORDER BY r.franja, r.neto_promedio_dia;
