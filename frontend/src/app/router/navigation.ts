import type { LucideIcon } from "lucide-react";
import {
  BarChart3,
  Boxes,
  ClipboardCheck,
  ClipboardList,
  FileSpreadsheet,
  Gauge,
  LayoutDashboard,
  ListChecks,
  Route,
  UserCheck,
  UserCircle2,
  Users,
  Warehouse,
  Truck,
} from "lucide-react";

import type { RolUsuario } from "@/shared/types/sistema";

export interface ElementoNavegacion {
  clave: string;
  titulo: string;
  ruta: string;
  grupo: "operaciones" | "productividad" | "administracion";
  icono: LucideIcon;
  descripcionCorta: string;
  rolesPermitidos: RolUsuario[];
}

export const GRUPOS_NAVEGACION: Record<ElementoNavegacion["grupo"], string> = {
  operaciones: "Operaciones",
  productividad: "Productividad",
  administracion: "Administracion",
};

export const ELEMENTOS_NAVEGACION: ElementoNavegacion[] = [
  {
    clave: "inicio",
    titulo: "Inicio",
    ruta: "/",
    grupo: "operaciones",
    icono: LayoutDashboard,
    descripcionCorta: "Resumen operativo del almacen",
    rolesPermitidos: ["ADMINISTRADOR", "SUPERVISOR"],
  },
  {
    clave: "almacenes",
    titulo: "Almacenes",
    ruta: "/almacenes",
    grupo: "operaciones",
    icono: Warehouse,
    descripcionCorta: "Sedes, pasillos, ubicaciones y mapa fisico",
    rolesPermitidos: ["ADMINISTRADOR", "SUPERVISOR"],
  },
  {
    clave: "inventario",
    titulo: "Inventario",
    ruta: "/inventario",
    grupo: "operaciones",
    icono: Boxes,
    descripcionCorta: "Productos, categorias, lotes, existencias y movimientos",
    rolesPermitidos: ["ADMINISTRADOR", "SUPERVISOR"],
  },
  {
    clave: "ordenes",
    titulo: "Ordenes",
    ruta: "/ordenes",
    grupo: "operaciones",
    icono: ClipboardList,
    descripcionCorta: "Gestion de pedidos y preparacion",
    rolesPermitidos: ["ADMINISTRADOR", "SUPERVISOR"],
  },
  {
    clave: "picking",
    titulo: "Picking",
    ruta: "/picking",
    grupo: "operaciones",
    icono: Route,
    descripcionCorta: "Oleadas y recorridos optimizados",
    rolesPermitidos: ["ADMINISTRADOR", "SUPERVISOR"],
  },
  {
    clave: "despachos",
    titulo: "Despachos",
    ruta: "/despachos",
    grupo: "operaciones",
    icono: Truck,
    descripcionCorta: "Validación y confirmación de salida de pedidos preparados",
    rolesPermitidos: ["ADMINISTRADOR", "SUPERVISOR"],
  },
  {
    clave: "mi-tarea-actual",
    titulo: "Mi tarea actual",
    ruta: "/operario/tarea-actual",
    grupo: "operaciones",
    icono: ClipboardCheck,
    descripcionCorta: "Recorrido asignado en curso",
    rolesPermitidos: ["OPERARIO"],
  },
  {
    clave: "mis-tareas",
    titulo: "Mis tareas",
    ruta: "/operario/mis-tareas",
    grupo: "operaciones",
    icono: ListChecks,
    descripcionCorta: "Cola personal de picking",
    rolesPermitidos: ["OPERARIO"],
  },
  {
    clave: "operarios",
    titulo: "Operarios",
    ruta: "/operarios",
    grupo: "productividad",
    icono: UserCheck,
    descripcionCorta: "Turnos, disponibilidad y asignacion",
    rolesPermitidos: ["ADMINISTRADOR", "SUPERVISOR"],
  },
  {
    clave: "indicadores",
    titulo: "Indicadores",
    ruta: "/indicadores",
    grupo: "productividad",
    icono: BarChart3,
    descripcionCorta: "Cumplimiento y metricas operativas",
    rolesPermitidos: ["ADMINISTRADOR", "SUPERVISOR"],
  },
  {
    clave: "reportes",
    titulo: "Reportes",
    ruta: "/reportes",
    grupo: "productividad",
    icono: FileSpreadsheet,
    descripcionCorta: "Consolidados y exportaciones",
    rolesPermitidos: ["ADMINISTRADOR", "SUPERVISOR"],
  },
  {
    clave: "mi-productividad",
    titulo: "Mi productividad",
    ruta: "/operario/productividad",
    grupo: "productividad",
    icono: Gauge,
    descripcionCorta: "Desempeno personal de alistamiento",
    rolesPermitidos: ["OPERARIO"],
  },
  {
    clave: "usuarios",
    titulo: "Usuarios y perfiles",
    ruta: "/usuarios",
    grupo: "administracion",
    icono: Users,
    descripcionCorta: "Administracion de cuentas y roles",
    rolesPermitidos: ["ADMINISTRADOR"],
  },
  {
    clave: "perfil",
    titulo: "Mi perfil",
    ruta: "/perfil",
    grupo: "administracion",
    icono: UserCircle2,
    descripcionCorta: "Informacion de la cuenta",
    rolesPermitidos: ["ADMINISTRADOR", "SUPERVISOR", "OPERARIO"],
  },
];

export function obtenerRutaInicialPorRol(rol: RolUsuario | null): string {
  if (rol === "OPERARIO") {
    return "/operario/tarea-actual";
  }
  return "/";
}

export function filtrarNavegacionPorRol(
  rol: RolUsuario | null,
): ElementoNavegacion[] {
  if (!rol) {
    return [];
  }
  return ELEMENTOS_NAVEGACION.filter((item) =>
    item.rolesPermitidos.includes(rol),
  );
}

export function resolverElementoPorRuta(
  pathname: string,
): ElementoNavegacion | undefined {
  if (pathname === "/") {
    return ELEMENTOS_NAVEGACION[0];
  }
  return ELEMENTOS_NAVEGACION.find(
    (item) => item.ruta !== "/" && pathname.startsWith(item.ruta),
  );
}
