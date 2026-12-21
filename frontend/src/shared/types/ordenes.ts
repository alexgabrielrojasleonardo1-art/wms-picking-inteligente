export interface ClientePedido {
  id: string;
  codigo: string;
  nombre: string;
  correo: string;
  telefono: string;
}

export interface LineaOrden {
  id: string;
  producto_id: string;
  sku: string;
  producto_nombre: string;
  cantidad_solicitada: string;
  cantidad_disponible: string;
  cantidad_atendida: string;
}

export interface OrdenPedido {
  id: string;
  numero: string;
  cliente_id: string;
  cliente_codigo: string;
  cliente_nombre: string;
  almacen_id: string;
  almacen_codigo: string;
  prioridad: "BAJA" | "NORMAL" | "ALTA" | "URGENTE";
  estado: "PENDIENTE" | "EN_PREPARACION" | "COMPLETADA" | "CANCELADA";
  fecha_solicitud: string;
  fecha_requerida: string;
  observaciones: string;
  lineas: LineaOrden[];
}
