-- Vista base para el análisis: viajes válidos entre estaciones públicas.
-- Excluye viajes con duración fuera de 1 s - 24 h y los que van o vienen de
-- estaciones no operativas (depósitos). Los viajes de ida y vuelta se mantienen
-- y se filtran según la pregunta.

CREATE OR REPLACE VIEW vw_viajes_analisis AS
SELECT v.*
FROM viajes v
JOIN estaciones eo ON eo.id_estacion = v.id_estacion_origen
JOIN estaciones ed ON ed.id_estacion = v.id_estacion_destino
WHERE v.duracion_valida
  AND eo.es_operativa
  AND ed.es_operativa;

-- Calendario: un registro por día del período cargado, con su tipo (hábil, fin de
-- semana, feriado) y el clima. Lo usan varias consultas del análisis.

CREATE OR REPLACE VIEW vw_calendario AS
SELECT
    d::date                                      AS fecha,
    EXTRACT(ISODOW FROM d)::int                  AS dia_semana,   -- 1 = lunes
    CASE
        WHEN f.fecha IS NOT NULL         THEN 'feriado'
        WHEN EXTRACT(ISODOW FROM d) >= 6 THEN 'fin_de_semana'
        ELSE 'habil'
    END                                          AS tipo_dia,
    c.temp_max,
    c.temp_min,
    c.precipitacion_mm,
    CASE
        WHEN c.precipitacion_mm >= 10 THEN 'lluvia_fuerte'
        WHEN c.precipitacion_mm >= 1  THEN 'lluvia_leve'
        ELSE 'seco'
    END                                          AS condicion
FROM generate_series((SELECT MIN(fecha) FROM clima_diario),
                     (SELECT MAX(fecha) FROM clima_diario),
                     interval '1 day') AS d
LEFT JOIN feriados     f ON f.fecha = d::date
LEFT JOIN clima_diario c ON c.fecha = d::date;

-- Franja horaria del día, usada para el análisis de rebalanceo.
CREATE OR REPLACE FUNCTION franja_horaria(ts timestamp) RETURNS text
LANGUAGE sql IMMUTABLE AS $$
    SELECT CASE
        WHEN EXTRACT(HOUR FROM ts) BETWEEN 0  AND 6  THEN '1_madrugada'
        WHEN EXTRACT(HOUR FROM ts) BETWEEN 7  AND 9  THEN '2_pico_manana'
        WHEN EXTRACT(HOUR FROM ts) BETWEEN 10 AND 15 THEN '3_mediodia'
        WHEN EXTRACT(HOUR FROM ts) BETWEEN 16 AND 19 THEN '4_pico_tarde'
        ELSE '5_noche'
    END
$$;
