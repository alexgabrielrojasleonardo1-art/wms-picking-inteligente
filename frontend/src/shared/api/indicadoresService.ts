import { httpClient } from "@/shared/api/httpClient";
import type { ProductividadResumen } from "@/shared/types/indicadores";

export const indicadoresService = {
  async obtenerProductividad(dias = 30): Promise<ProductividadResumen> {
    const { data } = await httpClient.get<ProductividadResumen>("/indicadores/productividad/", { params: { dias } });
    return data;
  },
};
