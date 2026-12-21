import { ChevronLeft, ChevronRight } from "lucide-react";

import { Button } from "@/shared/components/ui/Button";

interface ServerPaginationProps {
  total: number;
  pagina: number;
  tamanoPagina: number;
  totalPaginas: number;
  onCambiarPagina: (pagina: number) => void;
  onCambiarTamano: (tamano: number) => void;
}

export function ServerPagination({
  total,
  pagina,
  tamanoPagina,
  totalPaginas,
  onCambiarPagina,
  onCambiarTamano,
}: ServerPaginationProps) {
  if (total === 0) {
    return null;
  }

  const inicio = (pagina - 1) * tamanoPagina + 1;
  const fin = Math.min(pagina * tamanoPagina, total);
  const paginasSeguras = Math.max(1, totalPaginas);

  return (
    <div className="flex flex-col gap-3 border-t border-wms-border bg-wms-surface px-4 py-2.5 text-xs text-wms-ink-500 sm:flex-row sm:items-center sm:justify-between">
      <div className="tabular-nums">
        Mostrando <span className="font-semibold text-wms-ink-900">{inicio}</span>{" "}
        a <span className="font-semibold text-wms-ink-900">{fin}</span> de{" "}
        <span className="font-semibold text-wms-ink-900">{total}</span> registros
      </div>

      <div className="flex items-center gap-3">
        <label className="flex items-center gap-1.5">
          <span>Filas:</span>
          <select
            value={tamanoPagina}
            onChange={(e) => onCambiarTamano(Number(e.target.value))}
            aria-label="Filas por pagina"
            className="h-7 rounded border border-wms-borderStrong bg-wms-surface px-1.5 text-xs text-wms-ink-900"
          >
            {[5, 10, 20, 50].map((opcion) => (
              <option key={opcion} value={opcion}>
                {opcion}
              </option>
            ))}
          </select>
        </label>

        <div className="flex items-center gap-1">
          <Button
            size="sm"
            variant="secondary"
            disabled={pagina <= 1}
            onClick={() => onCambiarPagina(Math.max(1, pagina - 1))}
            aria-label="Pagina anterior"
          >
            <ChevronLeft className="h-3.5 w-3.5" />
          </Button>
          <span className="px-2 tabular-nums text-wms-ink-700">
            {pagina} / {paginasSeguras}
          </span>
          <Button
            size="sm"
            variant="secondary"
            disabled={pagina >= paginasSeguras}
            onClick={() => onCambiarPagina(Math.min(paginasSeguras, pagina + 1))}
            aria-label="Pagina siguiente"
          >
            <ChevronRight className="h-3.5 w-3.5" />
          </Button>
        </div>
      </div>
    </div>
  );
}
