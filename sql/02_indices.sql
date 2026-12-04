-- Índices para los patrones de consulta del análisis. Se crean después de la carga
-- porque construirlos sobre la tabla llena es más rápido que mantenerlos fila a fila.

CREATE INDEX ix_viajes_fecha_origen     ON viajes (fecha_origen);
CREATE INDEX ix_viajes_estacion_origen  ON viajes (id_estacion_origen, fecha_origen);
CREATE INDEX ix_viajes_estacion_destino ON viajes (id_estacion_destino, fecha_destino);
CREATE INDEX ix_viajes_usuario          ON viajes (id_usuario, fecha_origen);

ANALYZE estaciones;
ANALYZE usuarios;
ANALYZE clima_diario;
ANALYZE feriados;
ANALYZE viajes;
