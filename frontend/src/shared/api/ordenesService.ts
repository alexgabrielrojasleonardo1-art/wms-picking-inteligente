import { httpClient } from "@/shared/api/httpClient";
import type { ClientePedido, OrdenPedido } from "@/shared/types/ordenes";

export interface OrdenesResponse {
  total: number;
  resultados: OrdenPedido[];
}

export const ordenesService = {
  async listar(params?: { estado?: string; q?: string }): Promise<OrdenesResponse> {
    const { data } = await httpClient.get<OrdenesResponse>("/ordenes/", { params });
    return data;
  },
  async listarClientes(): Promise<ClientePedido[]> {
    const { data } = await httpClient.get<ClientePedido[]>("/ordenes/clientes/");
    return data;
  },
  async crearCliente(payload: { codigo: string; nombre: string; correo?: string }): Promise<ClientePedido> {
    const { data } = await httpClient.post<ClientePedido>("/ordenes/clientes/", payload);
    return data;
  },
  async crear(payload: {
    numero: string;
    cliente_id: string;
    almacen_id: string;
    fecha_solicitud: string;
    fecha_requerida: string;
    prioridad: string;
    observaciones?: string;
    lineas: Array<{ producto_id: string; cantidad: string }>;
  }): Promise<OrdenPedido> {
    const { data } = await httpClient.post<OrdenPedido>("/ordenes/", payload);
    return data;
  },
};
