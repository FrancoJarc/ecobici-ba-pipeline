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
