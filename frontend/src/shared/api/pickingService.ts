import { httpClient } from "@/shared/api/httpClient";
import type { ConsolidacionOrden, TareaPicking } from "@/shared/types/picking";

export const pickingService = {
  async listar(params?: { estado?: string }): Promise<TareaPicking[]> {
    const { data } = await httpClient.get<{ resultados: TareaPicking[] }>("/picking/tareas/", { params });
    return data.resultados;
  },
  async obtenerConsolidacion(): Promise<ConsolidacionOrden[]> {
    const { data } = await httpClient.get<{ resultados: ConsolidacionOrden[] }>("/picking/consolidacion/");
    return data.resultados;
  },
  async planificar(payload: { orden_id: string; operario_id: string }): Promise<TareaPicking> {
    const { data } = await httpClient.post<TareaPicking>("/picking/tareas/", payload);
    return data;
  },
  async planificarLote(payload: { orden_ids: string[]; operario_id: string }): Promise<TareaPicking> {
    const { data } = await httpClient.post<TareaPicking>("/picking/lotes/", payload);
    return data;
  },
  async planificarLoteZonal(payload: { orden_ids: string[]; asignaciones: Array<{ zona_id: string; operario_id: string }> }): Promise<TareaPicking[]> {
    const { data } = await httpClient.post<{ tareas: TareaPicking[] }>("/picking/lotes/zonas/", payload);
    return data.tareas;
  },
  async reasignar(tareaId: string, operarioId: string): Promise<TareaPicking> {
    const { data } = await httpClient.post<TareaPicking>(`/picking/tareas/${tareaId}/reasignar/`, { operario_id: operarioId });
    return data;
  },
  async cancelar(tareaId: string): Promise<TareaPicking> {
    const { data } = await httpClient.post<TareaPicking>(`/picking/tareas/${tareaId}/cancelar/`);
    return data;
  },
  async obtenerActual(): Promise<TareaPicking | null> {
    const { data } = await httpClient.get<{ tarea: TareaPicking | null }>("/picking/mi-tarea/");
    return data.tarea;
  },
  async listarPropias(): Promise<TareaPicking[]> {
    const { data } = await httpClient.get<{ resultados: TareaPicking[] }>("/picking/tareas/");
    return data.resultados;
  },
  async iniciar(tareaId: string): Promise<TareaPicking> {
    const { data } = await httpClient.post<TareaPicking>(`/picking/tareas/${tareaId}/iniciar/`);
    return data;
  },
  async confirmar(lineaId: string, payload: { cantidad_real: string; observacion: string }): Promise<TareaPicking> {
    const { data } = await httpClient.post<TareaPicking>(`/picking/lineas/${lineaId}/confirmar/`, payload);
    return data;
  },
};
