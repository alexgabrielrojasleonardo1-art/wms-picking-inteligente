import { httpClient } from "@/shared/api/httpClient";
import type { DashboardResumenResponse } from "@/shared/types/inventario";

export const dashboardService = {
  async obtenerResumen(): Promise<DashboardResumenResponse> {
    const { data } = await httpClient.get<DashboardResumenResponse>(
      "/dashboard/resumen/",
    );
    return data;
  },
};
