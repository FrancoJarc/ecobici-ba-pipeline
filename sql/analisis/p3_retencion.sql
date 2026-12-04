-- P3. De los usuarios que se registraron en 2025, ¿cuántos llegan a viajar y cuántos
-- siguen activos 1, 2 y 3 meses después? ¿Cambia por edad o género?
--
-- Activación: el usuario hizo al menos un viaje dentro de los 30 días de su alta.
-- Retención en el mes N: hizo al menos un viaje en el N-ésimo mes calendario posterior
-- al de su alta (alta en marzo -> mes 1 = abril).
-- Solo se usan cohortes con los meses de observación completos dentro de 2025.

-- (a) Retención por cohorte mensual de alta.
WITH actividad AS (
    SELECT DISTINCT v.id_usuario, DATE_TRUNC('month', v.fecha_origen)::date AS mes
    FROM viajes v
    JOIN usuarios u USING (id_usuario)
),
primer_viaje AS (
    SELECT id_usuario, MIN(fecha_origen) AS primer_viaje
    FROM viajes
    GROUP BY id_usuario
),
usuarios_cohorte AS (
    SELECT u.id_usuario,
           DATE_TRUNC('month', u.fecha_alta)::date                         AS cohorte,
           p.primer_viaje IS NOT NULL
               AND p.primer_viaje < u.fecha_alta + INTERVAL '30 days'      AS activado
    FROM usuarios u
    LEFT JOIN primer_viaje p USING (id_usuario)
)
SELECT uc.cohorte,
       COUNT(*)                                                              AS altas,
       ROUND(100.0 * AVG(uc.activado::int), 1)                               AS pct_activados_30d,
       ROUND(100.0 * COUNT(*) FILTER (WHERE a1.mes IS NOT NULL) / COUNT(*), 1) AS pct_activos_mes_1,
       ROUND(100.0 * COUNT(*) FILTER (WHERE a2.mes IS NOT NULL) / COUNT(*), 1) AS pct_activos_mes_2,
       ROUND(100.0 * COUNT(*) FILTER (WHERE a3.mes IS NOT NULL) / COUNT(*), 1) AS pct_activos_mes_3
FROM usuarios_cohorte uc
LEFT JOIN actividad a1 ON a1.id_usuario = uc.id_usuario AND a1.mes = uc.cohorte + INTERVAL '1 month'
LEFT JOIN actividad a2 ON a2.id_usuario = uc.id_usuario AND a2.mes = uc.cohorte + INTERVAL '2 months'
LEFT JOIN actividad a3 ON a3.id_usuario = uc.id_usuario AND a3.mes = uc.cohorte + INTERVAL '3 months'
WHERE uc.cohorte <= DATE '2025-09-01'
GROUP BY uc.cohorte
ORDER BY uc.cohorte;

-- (b) Activación y retención al mes 3 por segmento (cohortes enero-septiembre).
WITH actividad AS (
    SELECT DISTINCT v.id_usuario, DATE_TRUNC('month', v.fecha_origen)::date AS mes
    FROM viajes v
    JOIN usuarios u USING (id_usuario)
),
primer_viaje AS (
    SELECT id_usuario, MIN(fecha_origen) AS primer_viaje
    FROM viajes
    GROUP BY id_usuario
),
base AS (
    SELECT u.id_usuario, u.genero,
           CASE WHEN u.tiene_dni THEN 'con DNI' ELSE 'sin DNI' END          AS dni,
           CASE
               WHEN u.edad IS NULL THEN 'sin dato'
               WHEN u.edad < 25    THEN '15-24'
               WHEN u.edad < 35    THEN '25-34'
               WHEN u.edad < 50    THEN '35-49'
               ELSE                     '50+'
           END                                                              AS rango_edad,
           DATE_TRUNC('month', u.fecha_alta)::date                          AS cohorte,
           p.primer_viaje IS NOT NULL
               AND p.primer_viaje < u.fecha_alta + INTERVAL '30 days'       AS activado
    FROM usuarios u
    LEFT JOIN primer_viaje p USING (id_usuario)
    WHERE u.fecha_alta < DATE '2025-10-01'
)
SELECT 'edad' AS dimension, b.rango_edad AS segmento, COUNT(*) AS altas,
       ROUND(100.0 * AVG(b.activado::int), 1)                                AS pct_activados_30d,
       ROUND(100.0 * COUNT(a.mes) / COUNT(*), 1)                             AS pct_activos_mes_3
FROM base b
LEFT JOIN actividad a ON a.id_usuario = b.id_usuario AND a.mes = b.cohorte + INTERVAL '3 months'
GROUP BY b.rango_edad
UNION ALL
SELECT 'genero', b.genero, COUNT(*),
       ROUND(100.0 * AVG(b.activado::int), 1),
       ROUND(100.0 * COUNT(a.mes) / COUNT(*), 1)
FROM base b
LEFT JOIN actividad a ON a.id_usuario = b.id_usuario AND a.mes = b.cohorte + INTERVAL '3 months'
GROUP BY b.genero
UNION ALL
-- Usuarios sin DNI registrado (probablemente extranjeros o turistas: hipótesis, la
-- fuente no lo documenta). Concentran casi todo el género OTHER.
SELECT 'dni', b.dni, COUNT(*),
       ROUND(100.0 * AVG(b.activado::int), 1),
       ROUND(100.0 * COUNT(a.mes) / COUNT(*), 1)
FROM base b
LEFT JOIN actividad a ON a.id_usuario = b.id_usuario AND a.mes = b.cohorte + INTERVAL '3 months'
GROUP BY b.dni
ORDER BY 1, 2;
