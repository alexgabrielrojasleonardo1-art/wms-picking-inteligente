import type { ReactNode } from "react";
import { AlertTriangle, CheckCircle2, X } from "lucide-react";

import { useUiStore } from "@/app/store/useUiStore";
import { Header } from "@/shared/components/layout/Header";
import { Sidebar } from "@/shared/components/layout/Sidebar";

export function AppShell({ children }: { children: ReactNode }) {
  const { notificacion, limpiarNotificacion } = useUiStore();

  return (
    <div className="flex min-h-screen bg-wms-canvas text-wms-ink-900">
      <Sidebar />
      <div className="flex min-w-0 flex-1 flex-col">
        <Header />
        <main className="flex-1 p-4 lg:p-6">
          <div className="mx-auto max-w-[1400px]">
            {notificacion ? (
              <div
                role={notificacion.tipo === "error" ? "alert" : "status"}
                className={`mb-4 flex items-center justify-between gap-3 rounded-md border px-4 py-2.5 text-xs font-medium ${
                  notificacion.tipo === "exito"
                    ? "border-wms-estado-okBorder bg-wms-estado-okBg text-wms-estado-ok"
                    : "border-wms-estado-errorBorder bg-wms-estado-errorBg text-wms-estado-error"
                }`}
              >
                <div className="flex items-center gap-2">
                  {notificacion.tipo === "exito" ? (
                    <CheckCircle2 className="h-4 w-4 shrink-0" aria-hidden="true" />
                  ) : (
                    <AlertTriangle className="h-4 w-4 shrink-0" aria-hidden="true" />
                  )}
                  <span>{notificacion.mensaje}</span>
                </div>
                <button
                  type="button"
                  onClick={limpiarNotificacion}
                  aria-label="Cerrar notificacion"
                  className="rounded p-0.5 opacity-80 hover:opacity-100"
                >
                  <X className="h-3.5 w-3.5" />
                </button>
              </div>
            ) : null}
            {children}
          </div>
        </main>
      </div>
    </div>
  );
}
