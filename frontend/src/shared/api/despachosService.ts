import { httpClient } from "@/shared/api/httpClient";

export interface Despacho {
  id: string;
  numero: string;
  orden_id: string;
  orden: string;
  cliente: string;
  estado: "PREPARADO" | "DESPACHADO";
  preparado_en: string;
  preparado_por: string;
  despachado_en: string | null;
  despachado_por: string | null;
  movimientos_salida: number;
  unidades_despachadas: string;
  lineas: Array<{ sku: string; producto: string; solicitada: string; atendida: string }>;
}

export const despachosService = {
  async listar(): Promise<Despacho[]> {
    const { data } = await httpClient.get<Despacho[]>("/ordenes/despachos/");
    return data;
  },
  async confirmar(id: string): Promise<void> {
    await httpClient.post(`/ordenes/despachos/${id}/confirmar/`);
  },
};
