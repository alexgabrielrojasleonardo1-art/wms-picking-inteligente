import axios, {
  type AxiosError,
  type InternalAxiosRequestConfig,
} from "axios";

import { useAuthStore } from "@/app/store/useAuthStore";
import type {
  ApiErrorEnvelope,
  RefreshResponse,
} from "@/shared/types/sistema";

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.trim() || "http://localhost:8000/api/v1";

export const BACKEND_ORIGIN = API_BASE_URL.replace(/\/api\/v1\/?$/, "");

export class ApiClientError extends Error {
  codigo: string;
  estadoHttp?: number;
  detalles?: Record<string, unknown>;

  constructor(
    mensaje: string,
    codigo = "ERROR_COMUNICACION",
    estadoHttp?: number,
    detalles?: Record<string, unknown>,
  ) {
    super(mensaje);
    this.name = "ApiClientError";
    this.codigo = codigo;
    this.estadoHttp = estadoHttp;
    this.detalles = detalles;
  }
}

export function leerCookie(nombre: string): string | null {
  if (typeof document === "undefined") {
    return null;
  }
  const prefijo = `${encodeURIComponent(nombre)}=`;
  const partes = document.cookie.split(";");
  for (const parte of partes) {
    const limpia = parte.trim();
    if (limpia.startsWith(prefijo)) {
      return decodeURIComponent(limpia.slice(prefijo.length));
    }
  }
  return null;
}

function formatearDetalleError(detalles: Record<string, unknown> | undefined): string | null {
  if (!detalles || typeof detalles !== "object") {
    return null;
  }
  const fragmentos: string[] = [];
  for (const [clave, valor] of Object.entries(detalles)) {
    if (Array.isArray(valor) && valor.length > 0) {
      fragmentos.push(`${clave}: ${String(valor[0])}`);
    } else if (typeof valor === "string" && valor.trim()) {
      fragmentos.push(valor.trim());
    }
  }
  return fragmentos.length > 0 ? fragmentos.join(" · ") : null;
}

function extraerMensajeError(error: AxiosError<ApiErrorEnvelope>): ApiClientError {
  if (error.response) {
    const payload = error.response.data;
    const codigo = payload?.error?.codigo || `HTTP_${error.response.status}`;
    const detalleTexto =
      codigo === "ERROR_SOLICITUD"
        ? formatearDetalleError(payload?.error?.detalles)
        : null;
    const mensajeBase =
      detalleTexto ||
      payload?.error?.mensaje ||
      payload?.detail ||
      (error.response.status === 403
        ? "No tienes permisos suficientes para realizar esta accion."
        : `Error HTTP ${error.response.status} al comunicarse con el servidor.`);
    return new ApiClientError(
      mensajeBase,
      codigo,
      error.response.status,
      payload?.error?.detalles,
    );
  }

  if (error.request) {
    return new ApiClientError(
      "No fue posible establecer conexion con el servidor backend.",
      "BACKEND_INACCESIBLE",
    );
  }

  return new ApiClientError(error.message);
}

function adjuntarCsrf(config: InternalAxiosRequestConfig): InternalAxiosRequestConfig {
  const metodo = (config.method || "get").toLowerCase();
  if (["post", "put", "patch", "delete"].includes(metodo)) {
    const csrf = leerCookie("csrftoken");
    if (csrf) {
      config.headers["X-CSRFToken"] = csrf;
    }
  }
  return config;
}

/** Cliente HTTP aislado para renovacion/logout sin disparar recursion de interceptores. */
export const refreshClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
  withCredentials: true,
  headers: {
    "Content-Type": "application/json",
    Accept: "application/json",
    "X-Auth-Transport": "cookie",
  },
});

refreshClient.interceptors.request.use(adjuntarCsrf);

export const httpClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
  withCredentials: true,
  headers: {
    "Content-Type": "application/json",
    Accept: "application/json",
    "X-Auth-Transport": "cookie",
  },
});

httpClient.interceptors.request.use((config) => {
  adjuntarCsrf(config);
  const token = useAuthStore.getState().accessToken;
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

interface RetryConfig extends InternalAxiosRequestConfig {
  _reintentado?: boolean;
}

let renovacionEnCurso: Promise<string> | null = null;

export async function solicitarRenovacionToken(): Promise<string> {
  if (!renovacionEnCurso) {
    renovacionEnCurso = refreshClient
      .post<RefreshResponse>("/auth/token/refresh/", {})
      .then((resp) => {
        const nuevoAccess = resp.data.access;
        useAuthStore.getState().actualizarAccessToken(nuevoAccess);
        return nuevoAccess;
      })
      .finally(() => {
        renovacionEnCurso = null;
      });
  }
  return renovacionEnCurso;
}

httpClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError<ApiErrorEnvelope>) => {
    const configOriginal = error.config as RetryConfig | undefined;
    const url = configOriginal?.url || "";
    const esRutaAuthPublica =
      url.includes("/auth/token/") ||
      url.includes("/auth/logout/");

    if (
      error.response?.status === 401 &&
      configOriginal &&
      !configOriginal._reintentado &&
      !esRutaAuthPublica &&
      useAuthStore.getState().accessToken
    ) {
      configOriginal._reintentado = true;
      try {
        const nuevoToken = await solicitarRenovacionToken();
        configOriginal.headers.Authorization = `Bearer ${nuevoToken}`;
        return httpClient(configOriginal);
      } catch {
        useAuthStore.getState().cerrarSesion();
        if (
          typeof window !== "undefined" &&
          window.location.pathname !== "/acceso"
        ) {
          window.location.assign("/acceso");
        }
        return Promise.reject(
          new ApiClientError(
            "Tu sesion ha expirado. Inicia sesion nuevamente.",
            "SESION_EXPIRADA",
            401,
          ),
        );
      }
    }

    return Promise.reject(extraerMensajeError(error));
  },
);
