import { useEffect, type ReactNode } from "react";
import { X } from "lucide-react";

interface ModalProps {
  abierto: boolean;
  titulo: string;
  subtitulo?: string;
  onCerrar: () => void;
  children: ReactNode;
  anchoMaximo?: "md" | "lg";
}

export function Modal({
  abierto,
  titulo,
  subtitulo,
  onCerrar,
  children,
  anchoMaximo = "lg",
}: ModalProps) {
  useEffect(() => {
    if (!abierto) {
      return;
    }
    const manejarTecla = (evento: KeyboardEvent) => {
      if (evento.key === "Escape") {
        onCerrar();
      }
    };
    document.addEventListener("keydown", manejarTecla);
    return () => document.removeEventListener("keydown", manejarTecla);
  }, [abierto, onCerrar]);

  if (!abierto) {
    return null;
  }

  const claseAncho = anchoMaximo === "md" ? "max-w-md" : "max-w-xl";

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4"
      role="dialog"
      aria-modal="true"
      aria-label={titulo}
    >
      <div
        className="fixed inset-0 bg-wms-navy-950/60"
        onClick={onCerrar}
        aria-hidden="true"
      />
      <div
        className={`relative z-10 w-full ${claseAncho} rounded-md border border-wms-border bg-wms-surface`}
      >
        <header className="flex items-start justify-between gap-3 border-b border-wms-border px-5 py-3.5">
          <div className="min-w-0">
            <h2 className="text-sm font-semibold text-wms-ink-900">{titulo}</h2>
            {subtitulo ? (
              <p className="mt-0.5 text-xs text-wms-ink-500">{subtitulo}</p>
            ) : null}
          </div>
          <button
            type="button"
            onClick={onCerrar}
            aria-label="Cerrar dialogo"
            className="rounded p-1 text-wms-ink-500 transition-colors hover:bg-wms-subtle hover:text-wms-ink-900"
          >
            <X className="h-4 w-4" />
          </button>
        </header>
        <div className="max-h-[80vh] overflow-y-auto px-5 py-4">{children}</div>
      </div>
    </div>
  );
}
