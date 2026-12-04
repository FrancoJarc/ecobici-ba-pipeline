# Hallazgos del análisis (2025)

Base: `vw_viajes_analisis`, con 3.155.689 viajes válidos entre estaciones públicas. Se excluyen
las duraciones fuera de 1 s - 24 h y los viajes desde o hacia el depósito del operador.
Consultas en [`sql/analisis/`](../sql/analisis/).

## Resumen

1. **El sistema es de uso laboral.** Un día hábil promedio tiene 10.661 viajes; un fin de semana,
   4.445 (2,4 veces menos). El pico es a la salida del trabajo (17 a 19 h), no a la entrada.
2. **El desbalance es predecible y se concentra en pocas estaciones.** Las terminales de tren
   (Constitución, Retiro) se vacían a la mañana y se llenan a la tarde. Puerto Madero hace
   exactamente lo inverso.
3. **La lluvia fuerte cae la demanda a la mitad.** Con 10 mm o más, los días hábiles tienen 45 %
   menos viajes que los días secos del mismo mes.
4. **Nueve de cada diez usuarios nuevos no se quedan.** El 70 % hace un viaje en su primer mes,
   pero solo el 10 % sigue activo tres meses después.

## P1. Rebalanceo

Balance neto (llegadas − salidas) promedio por día hábil, en las franjas pico.

| Franja | Se vacían (bicis/día) | Se llenan (bicis/día) |
|--------|-----------------------|-----------------------|
| Pico mañana (7-9 h) | Constitución −16,7 · Retiro II −11,3 · Retiro I −4,9 | Madero Office +13,5 · Juana Manso I +13,4 · Macacha Güemes +7,9 |
| Pico tarde (16-19 h) | Madero Office −8,9 · Juana Manso I −7,9 · Ingeniero Butty −7,3 | Constitución +20,6 · Juan de Garay +7,5 · Retiro II +5,9 |

- El patrón es **sistemático**: Constitución pierde bicis en el pico de la mañana el 94 % de los
  días hábiles, y Juana Manso I las acumula el 98 %.
- En el pico de la mañana, la red pierde en total unas 280 bicis por día en las estaciones con
  déficit. 19 estaciones son críticas (pierden 2 o más bicis por día en al menos el 70 % de los días).
- Lectura: llegan en tren a Constitución y Retiro, pedalean hasta las oficinas de Puerto Madero
  y Retiro, y hacen el camino inverso a la tarde.

**Recomendación:** una ruta fija de redistribución **antes de las 7 h**, de Puerto Madero
(Madero Office, Juana Manso I, Macacha Güemes) hacia Constitución y Retiro, y la ruta inversa
antes de las 16 h. Mover unas 30 bicis por turno cubriría el déficit promedio de las dos
terminales.

## P2. Demanda

| Tipo de día | Días | Viajes promedio |
|-------------|------|-----------------|
| Hábil | 244 | 10.661 |
| Feriado | 20 | 5.275 |
| Fin de semana | 101 | 4.445 |

- **Perfil horario hábil:** 513 viajes a las 8 h, 630 a las 13 h y 1.017 a las 17 h. Los
  feriados se parecen a un fin de semana, con algo más de demanda.
- **Lluvia** (días hábiles contra días hábiles secos del mismo mes):

  | Condición | Días | Variación |
  |-----------|------|-----------|
  | Lluvia leve (1-10 mm) | 38 | −5,5 % |
  | Lluvia fuerte (≥ 10 mm) | 21 | −45,1 % |

  El peor día del año fue el 19/08 (74,5 mm): 723 viajes, contra unos 11 mil de un día normal.
- **Temperatura** (días hábiles secos): la demanda es máxima entre 22 y 28 °C (13.451 viajes) y
  baja tanto con frío (< 15 °C: 7.393) como con calor extremo (≥ 33 °C: 10.045). Este corte
  mezcla clima y estación del año, así que hay que leerlo como tendencia, no como efecto aislado.

**Recomendación:** programar mantenimiento y retiro de bicis para reparación en días con
pronóstico de lluvia fuerte, fines de semana y el invierno. En esos momentos la demanda cae
entre 45 % y 60 % y la flota ociosa sobra.

## P3. Activación y retención de usuarios nuevos

Cohortes de alta de enero a septiembre de 2025 (138.329 usuarios).

| Métrica | Rango entre cohortes |
|---------|----------------------|
| Activados (viaje en los primeros 30 días) | 66 % - 72 % |
| Activos en el mes 1 | 14 % - 21 % |
| Activos en el mes 3 | 8 % - 12 % |

- La caída grande es **entre el primer viaje y el mes siguiente**. Después, la retención se
  estabiliza en torno al 10 %.
- **El segmento sin DNI** (16.763 altas, 12 %) casi no se activa (39 %) ni se retiene (0,9 % en
  el mes 3). Concentra casi todo el género `OTHER`. Hipótesis, sin confirmar en la fuente: son
  turistas o extranjeros que usan el servicio unos pocos días.
- **Por edad**, las diferencias son chicas: retienen algo más los de 15-24 años (11,2 %) y los
  de 50 o más (11,0 %) que los de 25-34 (8,7 %).
- **Por género**, los hombres retienen más que las mujeres: 12,7 % contra 9,3 % en el mes 3.

**Recomendación:** concentrar la activación en la **segunda semana** después del alta, con un
recordatorio o un beneficio por el segundo y el tercer viaje. Medir aparte a los usuarios sin
DNI: tratarlos como usuarios perdidos distorsiona la métrica de retención.

## P4. Red

- La mediana de la red es de **37,7 movimientos por día** por estación. El 20 % de estaciones más
  usadas concentra el 39 % de los movimientos.
- Las más usadas: Pacífico (176,8 por día), Plaza de la Shoá (174,9) y Julieta Lanteri (152,5).
- **6 estaciones tienen menos de 10 movimientos por día.** Entre ellas: Parque Olímpico (4,3),
  Barrio 31 (7,5), Aeroparque (8,3) y Plaza José C. Paz (9,5). `-CDO CUCHA CUCHA-` (1,9) parece
  una ubicación operativa, no una estación pública (a confirmar).
- **Corredores principales:** Pacífico ↔ Plaza de la Shoá (8.460 viajes en el año, en ambos
  sentidos), MALBA ↔ Facultad de Derecho (4.370) y Puerto Madero ↔ Retiro II (Madero Office y
  Juana Manso I, 98-99 % en días hábiles).

**Recomendación:** evaluar la reubicación de las estaciones con menos de 10 movimientos por día
hacia los corredores con más demanda. Antes de decidir, conviene revisar la cobertura social:
Barrio 31 puede justificarse por acceso, no por volumen.

## Limitaciones

- No hay datos de stock por estación. El desbalance se infiere de los flujos: indica dónde hacen
  falta bicis, no cuántas faltaron realmente.
- Un solo año: no se puede separar estacionalidad de tendencia.
- La retención solo cubre a los usuarios dados de alta en 2025.
- El clima es un único punto (centro de la Ciudad) para toda la red.
