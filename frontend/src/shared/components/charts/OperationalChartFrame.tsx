import type { ReactNode } from "react";
import { BarChart3 } from "lucide-react";

import { Panel } from "@/shared/components/ui/Panel";
import { EmptyState, LoadingState } from "@/shared/components/ui/StateDisplay";

interface OperationalChartFrameProps {
  titulo: string;
  subtitulo?: string;
  cargando?: boolean;
  tieneDatos?: boolean;
  mensajeVacio?: string;
  children?: ReactNode;
}

/**
 * Contenedor base para visualizaciones operativas con Recharts.
 * Garantiza estados consistentes de carga y ausencia de datos sin inventar series.
 */
export function OperationalChartFrame({
  titulo,
  subtitulo,
  cargando = false,
  tieneDatos = false,
  mensajeVacio = "No existen series operativas registradas todavia para graficar.",
  children,
}: OperationalChartFrameProps) {
  return (
    <Panel titulo={titulo} subtitulo={subtitulo}>
      {cargando ? (
        <LoadingState mensaje="Cargando serie estadistica..." />
      ) : !tieneDatos ? (
        <EmptyState
          titulo="Serie sin mediciones"
          descripcion={mensajeVacio}
          icono={<BarChart3 className="h-5 w-5" aria-hidden="true" />}
        />
      ) : (
        <div className="h-64 w-full">{children}</div>
      )}
    </Panel>
  );
}
