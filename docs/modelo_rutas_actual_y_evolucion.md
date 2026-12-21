# Modelo de rutas: estado y límites

## Datos que existen

- `Almacen`: código, nombre, cantidad declarada de pasillos y niveles.
- `Pasillo`: almacén, código, nombre, `orden_secuencia` y activo.
- `Ubicacion`: almacén, pasillo, texto de estante y nivel entero.
- El plan de picking toma de esas filas el orden de pasillo, estante y nivel.

No están persistidos el ancho/longitud de pasillos, distancias entre estantes, cruces, conectividad, puntos de entrada/salida ni circulación de un sentido. `orden_secuencia` ordena pasillos; no demuestra que sean adyacentes.

## Compatibilidad y siguiente modelo físico

El optimizador mantiene la coordenada actual como fallback. Sus unidades ponderadas (20 por pasillo, 2 por estante y 1 por nivel) y origen `(1, 1, 1)` son un proxy heredado, no mediciones del edificio. Los campos API históricos `*_m` tampoco convierten ese proxy en metros reales.

Cuando se midan las instalaciones, el modelo que encaja sin reinterpretar los registros existentes es una red opcional por almacén: nodos de cruce/entrada/salida y aristas transitables con longitud medida y sentido permitido; las ubicaciones se vinculan a un nodo de acceso. Dijkstra calcula coste entre ubicaciones y Held–Karp o heurísticas ordenan las paradas. Los almacenes sin esa red siguen usando el proxy. No se añaden distancias inventadas ni migraciones hasta disponer de planos y medidas validados.

## Comparación reproducible del proxy

Escenarios deterministas (semilla `20261221`), coordenadas aleatorias dentro de 8 pasillos, 20 estantes y 5 niveles. Coste en unidades proxy desde `(1,1,1)`, ruta abierta. Los tiempos son una ejecución local y no una garantía de rendimiento en producción.

| Paradas | Orden físico | Vecino | Vecino + 2-opt | Estrategia de producción | Tiempo producción |
|---:|---:|---:|---:|---|---:|
| 4 | 144 | 144 | 144 | exacta 144 | 0.247 ms |
| 8 | 243 | 243 | 243 | exacta 243 | 9.351 ms |
| 12 | 265 | 253 | 253 | exacta 253 | 436.387 ms |
| 13 | 319 | 271 | 271 | vecino + 2-opt 271 | 2.104 ms |
| 20 | 497 | 424 | 410 | vecino + 2-opt 410 | 16.359 ms |
| 40 | 606 | 464 | 458 | vecino + 2-opt 458 | 159.832 ms |

En este conjunto exacta igualó la heurística para 4/8/12 paradas; no significa que la heurística sea óptima. La ruta exacta garantiza mínimo solo en el proxy para hasta 12 paradas. La heurística de rutas mayores no garantiza el mínimo global.
