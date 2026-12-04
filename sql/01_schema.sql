-- Modelo de datos de Ecobici: esquema estrella simple.
--   viajes      tabla de hechos (un viaje por fila)
--   estaciones  dimensión (FK desde viajes, origen y destino)
--   usuarios    altas del año; sin FK desde viajes porque solo cubre a los usuarios
--               registrados en el año (49 % de los viajeros 2025)
--   clima_diario, feriados  contexto por día para el análisis de demanda
--
-- Los timestamps son hora local de Buenos Aires, sin zona horaria, tal como vienen
-- en la fuente.
-- El script es idempotente: recrea las tablas en cada carga completa.

DROP VIEW IF EXISTS mart_balance_estacion, mart_demanda_diaria, mart_demanda_hora,
    mart_cohortes, mart_estaciones_uso, mart_corredores;
DROP VIEW IF EXISTS vw_viajes_analisis;
DROP VIEW IF EXISTS vw_calendario;
DROP TABLE IF EXISTS viajes;
DROP TABLE IF EXISTS estaciones;
DROP TABLE IF EXISTS usuarios;
DROP TABLE IF EXISTS clima_diario;
DROP TABLE IF EXISTS feriados;

CREATE TABLE estaciones (
    id_estacion   INTEGER PRIMARY KEY,
    nombre        TEXT NOT NULL,
    direccion     TEXT,
    lat           DOUBLE PRECISION,
    lon           DOUBLE PRECISION,
    es_operativa  BOOLEAN NOT NULL,
    CONSTRAINT ck_estaciones_ubicacion
        CHECK (NOT es_operativa OR (lat IS NOT NULL AND lon IS NOT NULL))
);

CREATE TABLE usuarios (
    id_usuario  BIGINT PRIMARY KEY,
    genero      TEXT NOT NULL,
    edad        SMALLINT CHECK (edad BETWEEN 15 AND 90),
    fecha_alta  TIMESTAMP NOT NULL,
    tiene_dni   BOOLEAN
);

CREATE TABLE clima_diario (
    fecha             DATE PRIMARY KEY,
    temp_max          NUMERIC(4, 1),
    temp_min          NUMERIC(4, 1),
    precipitacion_mm  NUMERIC(5, 1) CHECK (precipitacion_mm >= 0)
);

CREATE TABLE feriados (
    fecha   DATE PRIMARY KEY,
    tipo    TEXT NOT NULL,
    nombre  TEXT NOT NULL
);

CREATE TABLE viajes (
    id_recorrido         BIGINT PRIMARY KEY,
    fecha_origen         TIMESTAMP NOT NULL,
    fecha_destino        TIMESTAMP NOT NULL,
    duracion_s           INTEGER NOT NULL,
    id_estacion_origen   INTEGER NOT NULL REFERENCES estaciones (id_estacion),
    id_estacion_destino  INTEGER NOT NULL REFERENCES estaciones (id_estacion),
    id_usuario           BIGINT NOT NULL,
    modelo_bicicleta     TEXT NOT NULL,
    genero               TEXT NOT NULL,
    es_ida_vuelta        BOOLEAN NOT NULL,
    duracion_valida      BOOLEAN NOT NULL,
    CONSTRAINT ck_viajes_fechas CHECK (fecha_destino >= fecha_origen)
);
