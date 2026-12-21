import { httpClient } from "@/shared/api/httpClient";
import type {
  CatalogoModulosResponse,
  SaludSistemaResponse,
} from "@/shared/types/sistema";

export const sistemaService = {
  async obtenerSalud(): Promise<SaludSistemaResponse> {
    const { data } = await httpClient.get<SaludSistemaResponse>("/sistema/salud/");
    return data;
  },

  async obtenerModulos(): Promise<CatalogoModulosResponse> {
    const { data } = await httpClient.get<CatalogoModulosResponse>("/sistema/modulos/");
    return data;
  },
};
