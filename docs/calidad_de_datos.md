# Calidad de datos: hallazgos iniciales

Perfilado completo de los archivos originales de 2025, antes de cualquier limpieza.
Estos hallazgos definen las reglas de la etapa de limpieza y validación.

## Recorridos 2025 (`recorridos_2025.csv`)

3.156.182 filas, 17 columnas, 832 MB.

| Hallazgo | Magnitud | Tratamiento previsto |
|----------|----------|----------------------|
| `duracion_recorrido` es texto y los valores ≥ 1000 traen separador de miles (`"3,108"`). Una conversión numérica directa los vuelve nulos y descarta en silencio casi la mitad de los viajes. | 1.526.481 (48 %) | Quitar el separador antes de convertir a entero. Validar que no queden nulos tras la conversión. |
| La metadata del portal declara 15 columnas; el archivo trae 17 (incluye `modelo_bicicleta` y `género`). | Todo el archivo | Validar el esquema contra el archivo, no contra la ficha del portal. |
| Nombres de columnas inconsistentes: `Id_recorrido` (mayúscula) y `género` (con tilde). | 2 columnas | Normalizar a snake_case sin tildes. |
| IDs con sufijo de texto: `27699090BAEcobici`, `146BAEcobici`, `1177390BAEcobici`. | Recorrido, estaciones, usuario | Quitar el sufijo y castear a entero. Necesario para cruzar con usuarios, cuyo ID no tiene sufijo. |
| El ID de estación no coincide con el número del nombre (ID `471` → `"173 - EL LIBERTADOR"`). | Generalizado | Usar el ID como clave; el número del nombre es solo una etiqueta. |
| Estaciones con más de un nombre en el año (renombres o nombres nulos). | 7 estaciones | Tabla de estaciones con un nombre canónico por ID (el más reciente no nulo). |
| Duraciones mayores a 24 h (máximo 1.994.263 s ≈ 23 días). | 398 viajes | Marcar como inválidos y excluir del análisis de duración. |
| Duración mínima de 61 s: no hay viajes de menos de un minuto. | — | Indica un filtro previo en la fuente. Se documenta. |
| Viajes con la misma estación de origen y destino. | 275.733 (8,7 %) | Se conservan: pueden ser paseos o retiros fallidos. Se marcan con un flag. |
| Estación `510 - [Valet] Galpón` con coordenadas 0,0: es un depósito del operador, no una estación pública. | 1 estación; 176 viajes (todos como destino) | Marcar `es_operativa = false` y dejar sus coordenadas en nulo. Esos viajes se excluyen del análisis. |
| `género` nulo. | 8.601 | Imputar como `SIN DATO`. |
| Estación de origen sin nombre ni coordenadas. | 18 | Completar desde la tabla de estaciones por ID. |
| Estación de destino sin nombre o coordenadas. | 29; 1 sin ID | Completar por ID; descartar el viaje sin ID de destino. |
| Destino anterior al origen. | 0 | Sin acción; se mantiene como regla de validación. |
| IDs de recorrido duplicados. | 0 | Sin acción; se mantiene como regla de validación. |

## Usuarios 2025 (`usuarios_2025.csv`)

192.674 filas, 6 columnas.

| Hallazgo | Magnitud | Tratamiento previsto |
|----------|----------|----------------------|
| Contiene solo usuarios **dados de alta en 2025**, no todos los usuarios activos. | 49 % de los viajeros; 27 % de los viajes | Limitación de alcance (ver problema de negocio). |
| El 27 % de las altas de 2025 no registra viajes en 2025. | 52.141 usuarios | Hallazgo para P3. Las altas de diciembre tienen menos margen para viajar: se controla por cohorte. |
| Columnas con nombres no estándar: `ID Cliente`, `Customer Has Dni (Yes / No)`. | 2 columnas | Renombrar a `id_usuario` y `tiene_dni` (booleano). |
| Edades imposibles: mínimo −41, máximo 981. | 5 menores de 15, 97 mayores de 90, 17 no numéricas | Fuera de 15–90 → nulo. |
| Duplicados por ID. | 0 | Regla de validación. |
