-- P4. ¿Qué estaciones tienen uso bajo y qué pares origen-destino concentran la demanda?

-- (a) Uso por estación: movimientos (salidas + llegadas) por día de operación.
-- Se divide por los días entre el primer y el último movimiento de la estación, no por
-- 365, para no castigar a las estaciones inauguradas o dadas de baja durante el año.
WITH movimientos AS (
    SELECT id_estacion_origen AS id_estacion, fecha_origen::date AS fecha FROM vw_viajes_analisis
    UNION ALL
    SELECT id_estacion_destino, fecha_destino::date FROM vw_viajes_analisis
),
uso AS (
    SELECT e.id_estacion, e.nombre,
           MIN(m.fecha)                                                    AS primer_movimiento,
           MAX(m.fecha)                                                    AS ultimo_movimiento,
           COUNT(m.fecha)                                                  AS movimientos,
           ROUND(COUNT(m.fecha)::numeric / (MAX(m.fecha) - MIN(m.fecha) + 1), 1) AS movimientos_por_dia
    FROM estaciones e
    JOIN movimientos m USING (id_estacion)
    WHERE e.es_operativa
    GROUP BY 1, 2
)
SELECT id_estacion, nombre, primer_movimiento, ultimo_movimiento, movimientos_por_dia,
       ROUND(100 * PERCENT_RANK() OVER (ORDER BY movimientos_por_dia)::numeric, 0) AS percentil,
       ROUND(100.0 * SUM(movimientos) OVER (ORDER BY movimientos DESC)
             / SUM(movimientos) OVER (), 1)                                        AS pct_acumulado_red
FROM uso
ORDER BY movimientos_por_dia;

-- (b) Pares origen-destino más frecuentes (sin contar viajes de ida y vuelta).
SELECT eo.nombre                                   AS origen,
       ed.nombre                                   AS destino,
       COUNT(*)                                    AS viajes,
       ROUND(AVG(v.duracion_s) / 60.0, 1)          AS duracion_promedio_min,
       ROUND(100.0 * COUNT(*) FILTER (WHERE EXTRACT(ISODOW FROM v.fecha_origen) < 6)
             / COUNT(*), 0)                        AS pct_dias_habiles
FROM vw_viajes_analisis v
JOIN estaciones eo ON eo.id_estacion = v.id_estacion_origen
JOIN estaciones ed ON ed.id_estacion = v.id_estacion_destino
WHERE NOT v.es_ida_vuelta
GROUP BY 1, 2
ORDER BY viajes DESC
LIMIT 15;
