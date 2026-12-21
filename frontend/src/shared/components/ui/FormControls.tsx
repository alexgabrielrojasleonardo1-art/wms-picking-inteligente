import type {
  InputHTMLAttributes,
  ReactNode,
  SelectHTMLAttributes,
} from "react";
import { forwardRef } from "react";

interface FormFieldProps {
  id: string;
  etiqueta: string;
  ayuda?: string;
  error?: string;
  obligatorio?: boolean;
  children: ReactNode;
}

export function FormField({
  id,
  etiqueta,
  ayuda,
  error,
  obligatorio = false,
  children,
}: FormFieldProps) {
  return (
    <div className="space-y-1.5">
      <label
        htmlFor={id}
        className="block text-xs font-semibold uppercase tracking-wide text-wms-ink-700"
      >
        {etiqueta}
        {obligatorio ? (
          <span className="ml-1 text-wms-estado-error" aria-hidden="true">
            *
          </span>
        ) : null}
      </label>
      {children}
      {error ? (
        <p role="alert" className="text-xs font-medium text-wms-estado-error">
          {error}
        </p>
      ) : ayuda ? (
        <p className="text-xs text-wms-ink-500">{ayuda}</p>
      ) : null}
    </div>
  );
}

interface TextInputProps extends InputHTMLAttributes<HTMLInputElement> {
  conError?: boolean;
}

export const TextInput = forwardRef<HTMLInputElement, TextInputProps>(
  ({ conError = false, className = "", ...props }, ref) => (
    <input
      ref={ref}
      className={`h-9 w-full rounded border bg-wms-surface px-3 text-sm text-wms-ink-900 placeholder:text-wms-ink-400 focus:outline-none focus:ring-2 ${
        conError
          ? "border-wms-estado-error focus:border-wms-estado-error focus:ring-wms-estado-error/20"
          : "border-wms-borderStrong focus:border-wms-navy-700 focus:ring-wms-navy-700/20"
      } ${className}`}
      {...props}
    />
  ),
);
TextInput.displayName = "TextInput";

interface SelectInputProps extends SelectHTMLAttributes<HTMLSelectElement> {
  conError?: boolean;
}

export const SelectInput = forwardRef<HTMLSelectElement, SelectInputProps>(
  ({ conError = false, className = "", children, ...props }, ref) => (
    <select
      ref={ref}
      className={`h-9 w-full rounded border bg-wms-surface px-2.5 text-sm text-wms-ink-900 focus:outline-none focus:ring-2 ${
        conError
          ? "border-wms-estado-error focus:border-wms-estado-error focus:ring-wms-estado-error/20"
          : "border-wms-borderStrong focus:border-wms-navy-700 focus:ring-wms-navy-700/20"
      } ${className}`}
      {...props}
    >
      {children}
    </select>
  ),
);
SelectInput.displayName = "SelectInput";
