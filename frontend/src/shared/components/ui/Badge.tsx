import type { ReactNode } from "react";

export type BadgeVariant =
  | "operativo"
  | "advertencia"
  | "incidencia"
  | "acento"
  | "neutro";

interface BadgeProps {
  variante?: BadgeVariant;
  punto?: boolean;
  children: ReactNode;
  className?: string;
}

const ESTILOS_BADGE: Record<BadgeVariant, string> = {
  operativo:
    "bg-wms-estado-okBg text-wms-estado-ok border-wms-estado-okBorder",
  advertencia:
    "bg-wms-estado-warnBg text-wms-estado-warn border-wms-estado-warnBorder",
  incidencia:
    "bg-wms-estado-errorBg text-wms-estado-error border-wms-estado-errorBorder",
  acento:
    "bg-wms-amber-50 text-wms-estado-warn border-wms-amber-200",
  neutro:
    "bg-wms-subtle text-wms-ink-700 border-wms-border",
};

const COLORES_PUNTO: Record<BadgeVariant, string> = {
  operativo: "bg-wms-estado-ok",
  advertencia: "bg-wms-amber-500",
  incidencia: "bg-wms-estado-error",
  acento: "bg-wms-amber-500",
  neutro: "bg-wms-ink-500",
};

export function Badge({
  variante = "neutro",
  punto = false,
  children,
  className = "",
}: BadgeProps) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded border px-2 py-0.5 text-xs font-medium leading-4 ${ESTILOS_BADGE[variante]} ${className}`}
    >
      {punto ? (
        <span
          className={`h-1.5 w-1.5 rounded-full ${COLORES_PUNTO[variante]}`}
          aria-hidden="true"
        />
      ) : null}
      <span>{children}</span>
    </span>
  );
}
