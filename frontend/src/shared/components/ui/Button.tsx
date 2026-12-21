import type { ButtonHTMLAttributes, ReactNode } from "react";
import { Loader2 } from "lucide-react";

type ButtonVariant = "primary" | "secondary" | "ghost" | "danger";
type ButtonSize = "sm" | "md";

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  cargando?: boolean;
  iconoIzquierda?: ReactNode;
}

const VARIANTES: Record<ButtonVariant, string> = {
  primary:
    "bg-wms-navy-900 text-white border-wms-navy-900 hover:bg-wms-navy-700 focus-visible:ring-wms-navy-700",
  secondary:
    "bg-wms-surface text-wms-ink-900 border-wms-borderStrong hover:bg-wms-subtle focus-visible:ring-wms-navy-700",
  ghost:
    "bg-transparent text-wms-ink-700 border-transparent hover:bg-wms-subtle focus-visible:ring-wms-navy-700",
  danger:
    "bg-wms-estado-error text-white border-wms-estado-error hover:opacity-95 focus-visible:ring-wms-estado-error",
};

const TAMANOS: Record<ButtonSize, string> = {
  sm: "h-8 px-3 text-xs gap-1.5",
  md: "h-9 px-3.5 text-sm gap-2",
};

export function Button({
  variant = "secondary",
  size = "md",
  cargando = false,
  iconoIzquierda,
  disabled,
  className = "",
  children,
  ...props
}: ButtonProps) {
  return (
    <button
      disabled={disabled || cargando}
      className={`inline-flex items-center justify-center rounded border font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-1 disabled:cursor-not-allowed disabled:opacity-55 ${VARIANTES[variant]} ${TAMANOS[size]} ${className}`}
      {...props}
    >
      {cargando ? (
        <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
      ) : (
        iconoIzquierda
      )}
      <span>{children}</span>
    </button>
  );
}
