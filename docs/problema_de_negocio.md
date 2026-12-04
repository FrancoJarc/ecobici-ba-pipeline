# Problema de negocio

## Contexto

Ecobici es el sistema de bicicletas públicas de la Ciudad de Buenos Aires. En 2025 registró
**3.156.182 viajes** de **286.322 usuarios distintos** en **403 estaciones**, con una
estacionalidad marcada: octubre tuvo 344 mil viajes y junio 151 mil (−56 %).

## Cliente y decisión

**Cliente:** el área que opera el sistema (Secretaría de Transporte de la Ciudad y el operador
contratado).

**Decisión que tiene que tomar:** cómo asignar recursos operativos limitados (camiones de
redistribución, mantenimiento y acciones de captación de usuarios) para que haya bicis
disponibles donde y cuando se las necesita, y para que los usuarios nuevos se conviertan en
usuarios frecuentes.

## Preguntas

| # | Pregunta | Decisión que habilita | Métrica principal |
|---|----------|-----------------------|-------------------|
| P1 | ¿Qué estaciones pierden o acumulan bicicletas de forma sistemática, y en qué franjas horarias? | Priorizar estaciones y horarios para la redistribución. | Balance neto por estación y franja (llegadas − salidas). |
| P2 | ¿Cómo varía la demanda según hora, día de la semana, feriados y clima? | Dimensionar la flota en circulación y programar mantenimiento en ventanas de baja demanda. | Viajes por hora/día; variación en días de lluvia y feriados frente a días comparables. |
| P3 | De los usuarios que se registraron en 2025, ¿cuántos llegan a viajar y cuántos siguen activos 1, 2 y 3 meses después? ¿Cambia por edad o género? | Diseñar acciones de activación para el segmento que más abandona. | Tasa de activación y retención por cohorte mensual de alta. |
| P4 | ¿Qué estaciones tienen uso bajo y qué pares origen-destino concentran la demanda? | Reubicar estaciones poco usadas y reforzar corredores con más demanda. | Viajes por estación por día; top pares O-D. |

P1 a P3 son el núcleo del análisis. P4 es secundaria y se aborda si el tiempo lo permite.

## Alcance

- **Período:** año calendario 2025 completo (verificado: 12 meses, del 01/01 al 31/12).
- **Fuentes:** recorridos 2025 y usuarios 2025 (portal de datos abiertos de la Ciudad).
  Fuentes externas: clima diario (Open-Meteo) y feriados nacionales (ArgentinaDatos), para P2.
- **Fuera de alcance:** stock real de bicicletas por estación (no está publicado). El
  desbalance de P1 se infiere de los flujos, no del inventario, y se documenta como limitación.

## Limitaciones conocidas

- El archivo de usuarios contiene **solo las altas de 2025**: cubre el 49 % de los usuarios que
  viajaron y el 27 % de los viajes. Por eso P3 se limita a esa población y los análisis por edad
  no se extienden a todo el sistema. El género sí está en cada viaje.
- Un solo año no permite separar estacionalidad de tendencia.
