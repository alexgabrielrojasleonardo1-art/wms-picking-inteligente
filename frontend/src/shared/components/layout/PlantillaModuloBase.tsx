import type { ReactNode } from "react";
import type { LucideIcon } from "lucide-react";

import { Panel } from "@/shared/components/ui/Panel";
import { EmptyState } from "@/shared/components/ui/StateDisplay";

interface PlantillaModuloBaseProps {
  titulo: string;
  subtitulo: string;
  icono: LucideIcon;
  mensajeEstado: string;
  descripcionEstado: string;
  complementoInferior?: ReactNode;
}

export function PlantillaModuloBase({
  titulo,
  subtitulo,
  icono: Icono,
  mensajeEstado,
  descripcionEstado,
  complementoInferior,
}: PlantillaModuloBaseProps) {
  return (
    <div className="space-y-5">
      <div className="flex items-start gap-3 border-b border-wms-border pb-4">
        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded border border-wms-border bg-wms-surface text-wms-navy-900">
          <Icono className="h-5 w-5" aria-hidden="true" />
        </div>
        <div>
          <h1 className="text-xl font-semibold text-wms-ink-900">{titulo}</h1>
          <p className="mt-0.5 text-sm text-wms-ink-500">{subtitulo}</p>
        </div>
      </div>

      <Panel>
        <EmptyState
          titulo={mensajeEstado}
          descripcion={descripcionEstado}
          icono={<Icono className="h-5 w-5" aria-hidden="true" />}
        />
      </Panel>

      {complementoInferior}
    </div>
  );
}
