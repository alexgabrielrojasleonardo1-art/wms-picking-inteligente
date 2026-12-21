import type { BadgeVariant } from "@/shared/components/ui/Badge";
import type {
  EstadoLote,
  EstadoStockProducto,
  TipoMovimiento,
} from "@/shared/types/inventario";

export function formatearCantidad(valor: string | number | undefined): string {
  const numero = Number(valor ?? 0);
  if (Number.isNaN(numero)) {
    return "0";
  }
  return numero.toLocaleString("es-CO", {
    minimumFractionDigits: 0,
    maximumFractionDigits: 3,
  });
}

export const ETIQUETA_MOVIMIENTO: Record<
  TipoMovimiento,
  { texto: string; variante: BadgeVariant }
> = {
  ENTRADA: { texto: "Entrada", variante: "operativo" },
  SALIDA: { texto: "Salida", variante: "incidencia" },
  AJUSTE_POSITIVO: { texto: "Ajuste +", variante: "operativo" },
  AJUSTE_NEGATIVO: { texto: "Ajuste -", variante: "advertencia" },
  TRASLADO: { texto: "Traslado", variante: "neutro" },
};

export const BADGE_ESTADO_LOTE: Record<
  EstadoLote,
  { texto: string; variante: BadgeVariant }
> = {
  DISPONIBLE: { texto: "Disponible", variante: "operativo" },
  BLOQUEADO: { texto: "Bloqueado", variante: "advertencia" },
  VENCIDO: { texto: "Vencido", variante: "incidencia" },
  AGOTADO: { texto: "Agotado", variante: "neutro" },
};

export const BADGE_ESTADO_STOCK: Record<
  EstadoStockProducto,
  { texto: string; variante: BadgeVariant }
> = {
  DISPONIBLE: { texto: "Disponible", variante: "operativo" },
  STOCK_BAJO: { texto: "Stock bajo", variante: "advertencia" },
  AGOTADO: { texto: "Agotado", variante: "incidencia" },
};

export function formatearFechaCorta(iso: string | null | undefined): string {
  if (!iso) {
    return "—";
  }
  const fecha = iso.length === 10 ? new Date(`${iso}T00:00:00`) : new Date(iso);
  if (Number.isNaN(fecha.getTime())) {
    return iso;
  }
  return fecha.toLocaleDateString("es-CO");
}

export function formatearFechaHora(iso: string | null | undefined): string {
  if (!iso) {
    return "—";
  }
  const fecha = new Date(iso);
  if (Number.isNaN(fecha.getTime())) {
    return iso;
  }
  return fecha.toLocaleString("es-CO", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}
