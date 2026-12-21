import {
  ArrowLeftRight,
  Boxes,
  CalendarClock,
  ClipboardCheck,
  Layers,
  LayoutDashboard,
  Tags,
} from "lucide-react";
import { NavLink } from "react-router-dom";

const PESTANAS = [
  { to: "/inventario", label: "Resumen", icono: LayoutDashboard, end: true },
  { to: "/inventario/productos", label: "Productos", icono: Boxes, end: false },
  { to: "/inventario/categorias", label: "Categorias", icono: Tags, end: false },
  { to: "/inventario/lotes", label: "Lotes", icono: CalendarClock, end: false },
  {
    to: "/inventario/existencias",
    label: "Existencias",
    icono: Layers,
    end: false,
  },
  {
    to: "/inventario/movimientos",
    label: "Movimientos",
    icono: ArrowLeftRight,
    end: false,
  },
  { to: "/inventario/recepciones", label: "Recepciones", icono: ClipboardCheck, end: false },
] as const;

export function InventarioNav() {
  return (
    <nav
      aria-label="Secciones de inventario"
      className="flex gap-1 overflow-x-auto border-b border-wms-border bg-wms-surface px-2"
    >
      {PESTANAS.map((item) => {
        const Icono = item.icono;
        return (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.end}
            className={({ isActive }) =>
              `inline-flex shrink-0 items-center gap-1.5 border-b-2 px-3 py-2.5 text-xs font-medium transition-colors ${
                isActive
                  ? "border-wms-amber-500 text-wms-navy-900"
                  : "border-transparent text-wms-ink-500 hover:border-wms-borderStrong hover:text-wms-ink-900"
              }`
            }
          >
            <Icono className="h-3.5 w-3.5" aria-hidden="true" />
            <span>{item.label}</span>
          </NavLink>
        );
      })}
    </nav>
  );
}
