import { NavLink } from "react-router-dom";
import { ChevronLeft, ChevronRight, X } from "lucide-react";

import {
  GRUPOS_NAVEGACION,
  filtrarNavegacionPorRol,
  type ElementoNavegacion,
} from "@/app/router/navigation";
import { useAuthStore } from "@/app/store/useAuthStore";
import { useUiStore } from "@/app/store/useUiStore";

const ORDEN_GRUPOS: ElementoNavegacion["grupo"][] = [
  "operaciones",
  "productividad",
  "administracion",
];

function BrandMark() {
  return (
    <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded border border-wms-navy-600 bg-wms-navy-950">
      <svg
        width="18"
        height="18"
        viewBox="0 0 32 32"
        fill="none"
        aria-hidden="true"
      >
        <path
          d="M6 9.5L16 4.5L26 9.5V22.5L16 27.5L6 22.5V9.5Z"
          stroke="#E99A35"
          strokeWidth="2.4"
          strokeLinejoin="round"
        />
        <path
          d="M6 9.5L16 14.5L26 9.5M16 14.5V27.5"
          stroke="#FFFFFF"
          strokeWidth="2"
          strokeLinejoin="round"
        />
      </svg>
    </div>
  );
}

export function Sidebar() {
  const {
    sidebarColapsado,
    menuMovilAbierto,
    alternarSidebar,
    establecerMenuMovil,
  } = useUiStore();
  const { usuario, rolVisual } = useAuthStore();
  const elementosVisibles = filtrarNavegacionPorRol(rolVisual);

  const contenido = (enMovil: boolean) => {
    const colapsado = !enMovil && sidebarColapsado;

    return (
      <div className="flex h-full flex-col bg-wms-navy-900 text-slate-100">
        <div className="flex h-14 items-center justify-between border-b border-wms-navy-700 px-3">
          <div className="flex items-center gap-2.5 overflow-hidden">
            <BrandMark />
            {!colapsado ? (
              <div className="min-w-0">
                <p className="truncate text-sm font-semibold tracking-tight text-white">
                  Picking Inteligente
                </p>
                <p className="truncate text-[10px] font-medium uppercase tracking-wider text-slate-300">
                  Gestion de Almacenes
                </p>
              </div>
            ) : null}
          </div>

          {enMovil ? (
            <button
              type="button"
              onClick={() => establecerMenuMovil(false)}
              aria-label="Cerrar navegacion"
              className="rounded p-1 text-slate-300 hover:bg-wms-navy-700 hover:text-white"
            >
              <X className="h-4 w-4" />
            </button>
          ) : (
            <button
              type="button"
              onClick={alternarSidebar}
              aria-label={
                colapsado ? "Expandir barra lateral" : "Contraer barra lateral"
              }
              className="hidden rounded p-1 text-slate-300 hover:bg-wms-navy-700 hover:text-white lg:inline-flex"
            >
              {colapsado ? (
                <ChevronRight className="h-4 w-4" />
              ) : (
                <ChevronLeft className="h-4 w-4" />
              )}
            </button>
          )}
        </div>

        <nav
          aria-label="Navegacion principal"
          className="flex-1 space-y-5 overflow-y-auto px-2 py-4"
        >
          {ORDEN_GRUPOS.map((grupo) => {
            const elementos = elementosVisibles.filter(
              (item) => item.grupo === grupo,
            );
            if (elementos.length === 0) {
              return null;
            }
            return (
              <div key={grupo}>
                {!colapsado ? (
                  <p className="mb-1.5 px-2.5 text-[10px] font-semibold uppercase tracking-widest text-slate-400">
                    {GRUPOS_NAVEGACION[grupo]}
                  </p>
                ) : (
                  <div className="mx-2 mb-2 border-t border-wms-navy-700" />
                )}

                <ul className="space-y-0.5">
                  {elementos.map((item) => {
                    const Icono = item.icono;
                    return (
                      <li key={item.clave}>
                        <NavLink
                          to={item.ruta}
                          end={item.ruta === "/"}
                          title={colapsado ? item.titulo : undefined}
                          onClick={() => {
                            if (enMovil) {
                              establecerMenuMovil(false);
                            }
                          }}
                          className={({ isActive }) =>
                            `group relative flex items-center gap-2.5 rounded px-2.5 py-2 text-[13px] font-medium transition-colors ${
                              isActive
                                ? "bg-wms-navy-700 text-white"
                                : "text-slate-300 hover:bg-wms-navy-800 hover:text-white"
                            } ${colapsado ? "justify-center px-2" : ""}`
                          }
                        >
                          {({ isActive }) => (
                            <>
                              {isActive ? (
                                <span
                                  className="absolute inset-y-1 left-0 w-[3px] rounded-r bg-wms-amber-500"
                                  aria-hidden="true"
                                />
                              ) : null}
                              <Icono
                                className={`h-4 w-4 shrink-0 ${
                                  isActive
                                    ? "text-wms-amber-500"
                                    : "text-slate-400 group-hover:text-slate-200"
                                }`}
                                aria-hidden="true"
                              />
                              {!colapsado ? (
                                <span className="truncate">{item.titulo}</span>
                              ) : null}
                            </>
                          )}
                        </NavLink>
                      </li>
                    );
                  })}
                </ul>
              </div>
            );
          })}
        </nav>

        <div className="border-t border-wms-navy-700 px-3 py-3">
          {!colapsado ? (
            <div className="min-w-0">
              <p className="truncate text-xs font-medium text-white">
                {usuario?.nombre_completo ?? usuario?.username ?? "WMS"}
              </p>
              <p className="mt-0.5 truncate text-[11px] text-slate-300">
                {usuario?.rol.nombre ?? rolVisual ?? "Operacion"}
              </p>
            </div>
          ) : (
            <div className="mx-auto h-2 w-2 rounded-full bg-wms-amber-500" />
          )}
        </div>
      </div>
    );
  };

  return (
    <>
      <aside
        className={`hidden shrink-0 border-r border-wms-navy-950 transition-[width] duration-150 lg:block ${
          sidebarColapsado ? "w-16" : "w-64"
        }`}
      >
        {contenido(false)}
      </aside>

      {menuMovilAbierto ? (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <div
            className="fixed inset-0 bg-wms-navy-950/60"
            onClick={() => establecerMenuMovil(false)}
            aria-hidden="true"
          />
          <aside className="relative z-50 w-64 max-w-[85vw]">
            {contenido(true)}
          </aside>
        </div>
      ) : null}
    </>
  );
}
