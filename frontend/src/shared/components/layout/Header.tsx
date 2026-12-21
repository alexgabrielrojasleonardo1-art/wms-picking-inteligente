import { useMutation, useQueryClient } from "@tanstack/react-query";
import { ChevronRight, LogOut, Menu, UserCircle2 } from "lucide-react";
import { Link, useLocation, useNavigate } from "react-router-dom";

import {
  GRUPOS_NAVEGACION,
  obtenerRutaInicialPorRol,
  resolverElementoPorRuta,
} from "@/app/router/navigation";
import { useAuthStore } from "@/app/store/useAuthStore";
import { useUiStore } from "@/app/store/useUiStore";
import { authService } from "@/shared/api/authService";
import { Button } from "@/shared/components/ui/Button";

export function Header() {
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { establecerMenuMovil } = useUiStore();
  const { usuario, rolVisual, cerrarSesion } = useAuthStore();

  const elementoActual = resolverElementoPorRuta(pathname);
  const rutaInicio = obtenerRutaInicialPorRol(rolVisual);

  const mutacionLogout = useMutation({
    mutationFn: () => authService.cerrarSesion(),
    onSettled: () => {
      cerrarSesion();
      queryClient.clear();
      navigate("/acceso", { replace: true });
    },
  });

  return (
    <header className="sticky top-0 z-20 flex h-14 shrink-0 items-center justify-between gap-4 border-b border-wms-border bg-wms-surface px-4 lg:px-6">
      <div className="flex min-w-0 items-center gap-3">
        <button
          type="button"
          onClick={() => establecerMenuMovil(true)}
          aria-label="Abrir navegacion"
          className="inline-flex h-8 w-8 items-center justify-center rounded border border-wms-border text-wms-ink-700 hover:bg-wms-subtle lg:hidden"
        >
          <Menu className="h-4 w-4" />
        </button>

        <nav aria-label="Migas de pan" className="min-w-0">
          <ol className="flex items-center gap-1.5 text-xs text-wms-ink-500">
            <li>
              <Link
                to={rutaInicio}
                className="font-medium hover:text-wms-navy-900"
              >
                Inicio
              </Link>
            </li>
            {elementoActual && elementoActual.ruta !== "/" ? (
              <>
                <ChevronRight
                  className="h-3.5 w-3.5 text-wms-ink-400"
                  aria-hidden="true"
                />
                <li className="hidden sm:inline">
                  {GRUPOS_NAVEGACION[elementoActual.grupo]}
                </li>
                <ChevronRight
                  className="hidden h-3.5 w-3.5 text-wms-ink-400 sm:inline"
                  aria-hidden="true"
                />
                <li className="truncate font-semibold text-wms-ink-900">
                  {elementoActual.titulo}
                </li>
              </>
            ) : (
              <>
                <ChevronRight
                  className="h-3.5 w-3.5 text-wms-ink-400"
                  aria-hidden="true"
                />
                <li className="truncate font-semibold text-wms-ink-900">
                  Resumen Operativo
                </li>
              </>
            )}
          </ol>
        </nav>
      </div>

      <div className="flex items-center gap-2">
        <Link
          to="/perfil"
          className="inline-flex h-8 items-center gap-2 rounded border border-wms-border bg-wms-canvas px-2.5 text-xs font-medium text-wms-ink-900 transition-colors hover:border-wms-borderStrong"
        >
          <UserCircle2
            className="h-3.5 w-3.5 text-wms-navy-700"
            aria-hidden="true"
          />
          <span className="max-w-[160px] truncate">
            {usuario?.nombre_completo || usuario?.username || "Perfil"}
          </span>
          {rolVisual ? (
            <span className="hidden rounded bg-wms-navy-900 px-1.5 py-0.5 text-[10px] font-medium text-white sm:inline">
              {usuario?.rol.nombre ?? rolVisual}
            </span>
          ) : null}
        </Link>

        <Button
          size="sm"
          variant="ghost"
          cargando={mutacionLogout.isPending}
          onClick={() => mutacionLogout.mutate()}
          aria-label="Cerrar sesion"
          title="Cerrar sesion"
          iconoIzquierda={<LogOut className="h-3.5 w-3.5" />}
        >
          <span className="hidden sm:inline">Salir</span>
        </Button>
      </div>
    </header>
  );
}
