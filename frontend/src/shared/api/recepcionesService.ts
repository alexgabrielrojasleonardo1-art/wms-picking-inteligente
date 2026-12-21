import { httpClient } from "@/shared/api/httpClient";

export interface LineaRecepcion {
  id: string;
  producto_id: string;
  sku: string;
  producto: string;
  ubicacion_destino_id: string;
  ubicacion: string;
  lote_id: string | null;
  codigo_lote: string;
  cantidad_esperada: string;
  cantidad_recibida: string;
  diferencia: string;
}

export interface Recepcion {
  id: string;
  codigo: string;
  proveedor: string;
  referencia_documental: string;
  estado: "BORRADOR" | "CONFIRMADA";
  creado_en: string;
  creado_por_id: string | null;
  confirmada_en: string | null;
  confirmada_por_id: string | null;
  lineas: LineaRecepcion[];
}

export interface CrearRecepcionPayload {
  proveedor: string;
  referencia_documental: string;
  lineas: Array<{
    producto_id: string;
    ubicacion_destino_id: string;
    lote_id?: string | null;
    codigo_lote_nuevo?: string;
    vencimiento_lote_nuevo?: string | null;
    cantidad_esperada: string;
    cantidad_recibida: string;
  }>;
}

export const recepcionesService = {
  async listar(): Promise<Recepcion[]> {
    const { data } = await httpClient.get<Recepcion[]>("/inventario/recepciones/");
    return data;
  },
  async crear(payload: CrearRecepcionPayload): Promise<Recepcion> {
    const { data } = await httpClient.post<Recepcion>("/inventario/recepciones/", payload);
    return data;
  },
  async confirmar(id: string): Promise<Recepcion> {
    const { data } = await httpClient.post<Recepcion>(`/inventario/recepciones/${id}/confirmar/`);
    return data;
  },
};
