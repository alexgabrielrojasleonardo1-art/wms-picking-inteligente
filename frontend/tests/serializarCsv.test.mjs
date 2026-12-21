import assert from "node:assert/strict";
import test from "node:test";

import { serializarCsv } from "../src/shared/api/serializarCsv.mjs";

test("el CSV conserva sin cambios las filas consultadas en la API y escapa delimitadores", () => {
  const filaApi = {
    numero_orden: "PED-104",
    operario: 'Ana "A" Pérez',
    estado: "COMPLETADA",
    discrepancias: 1,
    observacion: "Faltó, una unidad",
  };
  assert.equal(
    serializarCsv([filaApi]),
    '"numero_orden","operario","estado","discrepancias","observacion"\n"PED-104","Ana ""A"" Pérez","COMPLETADA","1","Faltó, una unidad"',
  );
  assert.equal(serializarCsv([]), "");
});
