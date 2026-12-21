import type { ReactNode } from "react";
import { AlertTriangle, Inbox, Loader2, RefreshCw } from "lucide-react";

import { Button } from "@/shared/components/ui/Button";

export function LoadingState({
  mensaje = "Consultando informacion del sistema...",
}: {
  mensaje?: string;
}) {
  return (
    <div
      role="status"
      className="flex flex-col items-center justify-center gap-2.5 px-6 py-10 text-center"
    >
      <Loader2
        className="h-5 w-5 animate-spin text-wms-navy-700"
        aria-hidden="true"
      />
      <p className="text-sm font-medium text-wms-ink-700">{mensaje}</p>
    </div>
  );
}

export function ErrorState({
  titulo = "No fue posible cargar los datos",
  mensaje,
  codigo,
  onReintentar,
}: {
  titulo?: string;
  mensaje: string;
  codigo?: string;
  onReintentar?: () => void;
}) {
  return (
    <div
      role="alert"
      className="rounded-md border border-wms-estado-errorBorder bg-wms-estado-errorBg p-4"
    >
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div className="flex items-start gap-3">
          <AlertTriangle
            className="mt-0.5 h-5 w-5 shrink-0 text-wms-estado-error"
            aria-hidden="true"
          />
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="text-sm font-semibold text-wms-estado-error">
                {titulo}
              </h3>
              {codigo ? (
                <span className="rounded border border-wms-estado-errorBorder bg-white px-1.5 py-0.5 font-mono text-[11px] text-wms-estado-error">
                  {codigo}
                </span>
              ) : null}
            </div>
            <p className="mt-1 text-xs leading-5 text-wms-ink-700">{mensaje}</p>
          </div>
        </div>
        {onReintentar ? (
          <Button
            size="sm"
            variant="secondary"
            onClick={onReintentar}
            iconoIzquierda={<RefreshCw className="h-3.5 w-3.5" />}
          >
            Reintentar
          </Button>
        ) : null}
      </div>
    </div>
  );
}

export function EmptyState({
  titulo,
  descripcion,
  icono,
  accion,
}: {
  titulo: string;
  descripcion: string;
  icono?: ReactNode;
  accion?: ReactNode;
}) {
  return (
    <div className="flex flex-col items-center justify-center px-6 py-10 text-center">
      <div className="flex h-10 w-10 items-center justify-center rounded-md border border-wms-border bg-wms-subtle text-wms-ink-500">
        {icono || <Inbox className="h-5 w-5" aria-hidden="true" />}
      </div>
      <h3 className="mt-3 text-sm font-semibold text-wms-ink-900">{titulo}</h3>
      <p className="mt-1 max-w-md text-xs leading-5 text-wms-ink-500">
        {descripcion}
      </p>
      {accion ? <div className="mt-4">{accion}</div> : null}
    </div>
  );
}
