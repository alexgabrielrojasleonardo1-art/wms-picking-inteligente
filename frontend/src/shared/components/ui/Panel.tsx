import type { ReactNode } from "react";

interface PanelProps {
  titulo?: string;
  subtitulo?: string;
  acciones?: ReactNode;
  children: ReactNode;
  sinRelleno?: boolean;
  className?: string;
}

export function Panel({
  titulo,
  subtitulo,
  acciones,
  children,
  sinRelleno = false,
  className = "",
}: PanelProps) {
  return (
    <section
      className={`rounded-md border border-wms-border bg-wms-surface ${className}`}
    >
      {titulo || acciones ? (
        <header className="flex flex-wrap items-center justify-between gap-3 border-b border-wms-border px-4 py-3">
          <div className="min-w-0">
            {titulo ? (
              <h2 className="text-sm font-semibold text-wms-ink-900">{titulo}</h2>
            ) : null}
            {subtitulo ? (
              <p className="mt-0.5 text-xs text-wms-ink-500">{subtitulo}</p>
            ) : null}
          </div>
          {acciones ? <div className="flex items-center gap-2">{acciones}</div> : null}
        </header>
      ) : null}
      <div className={sinRelleno ? "" : "p-4"}>{children}</div>
    </section>
  );
}
