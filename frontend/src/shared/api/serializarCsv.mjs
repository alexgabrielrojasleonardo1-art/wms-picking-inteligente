/** Serializa las filas mostradas del reporte, conservando orden y valores de API. */
export function serializarCsv(filas) {
  if (!filas.length) return "";
  const claves = Object.keys(filas[0]);
  const escapar = (valor) => `"${String(valor ?? "").replaceAll('"', '""')}"`;
  return [
    claves.map(escapar).join(","),
    ...filas.map((fila) => claves.map((clave) => escapar(fila[clave])).join(",")),
  ].join("\n");
}
