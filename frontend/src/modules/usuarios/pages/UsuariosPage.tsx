import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Pencil,
  Power,
  Search,
  Shield,
  UserPlus,
  Users,
} from "lucide-react";

import { useAuthStore } from "@/app/store/useAuthStore";
import { useUiStore } from "@/app/store/useUiStore";
import {
  AsignarRolModal,
  CrearUsuarioModal,
  EditarUsuarioModal,
} from "@/modules/usuarios/components/UsuarioModales";
import { ApiClientError } from "@/shared/api/httpClient";
import { usuariosService } from "@/shared/api/usuariosService";
import { Badge, type BadgeVariant } from "@/shared/components/ui/Badge";
import { Button } from "@/shared/components/ui/Button";
import { SelectInput, TextInput } from "@/shared/components/ui/FormControls";
import { Modal } from "@/shared/components/ui/Modal";
import { ServerPagination } from "@/shared/components/ui/ServerPagination";
import {
  EmptyState,
  ErrorState,
  LoadingState,
} from "@/shared/components/ui/StateDisplay";
import type { RolUsuario, Usuario } from "@/shared/types/sistema";

const VARIANTE_ROL: Record<RolUsuario, BadgeVariant> = {
  ADMINISTRADOR: "acento",
  SUPERVISOR: "neutro",
  OPERARIO: "neutro",
};

export function UsuariosPage() {
  const queryClient = useQueryClient();
  const notificarExito = useUiStore((s) => s.notificarExito);
  const usuarioActualId = useAuthStore((state) => state.usuario?.id);

  const [busqueda, setBusqueda] = useState("");
  const [filtroRol, setFiltroRol] = useState<RolUsuario | "">("");
  const [filtroEstado, setFiltroEstado] = useState<"activo" | "inactivo" | "">(
    "",
  );
  const [pagina, setPagina] = useState(1);
  const [tamanoPagina, setTamanoPagina] = useState(10);

  const [modalCrearAbierto, setModalCrearAbierto] = useState(false);
  const [usuarioEditando, setUsuarioEditando] = useState<Usuario | null>(null);
  const [usuarioRol, setUsuarioRol] = useState<Usuario | null>(null);
  const [usuarioToggleEstado, setUsuarioToggleEstado] = useState<Usuario | null>(
    null,
  );

  const consultaRoles = useQuery({
    queryKey: ["roles"],
    queryFn: () => usuariosService.listarRoles(),
  });

  const consultaUsuarios = useQuery({
    queryKey: [
      "usuarios",
      { busqueda, filtroRol, filtroEstado, pagina, tamanoPagina },
    ],
    queryFn: () =>
      usuariosService.listar({
        busqueda,
        rol: filtroRol,
        estado: filtroEstado,
        pagina,
        tamano_pagina: tamanoPagina,
      }),
  });

  const mutacionEstado = useMutation({
    mutationFn: (objetivo: Usuario) =>
      objetivo.activo
        ? usuariosService.desactivar(objetivo.id)
        : usuariosService.activar(objetivo.id),
    onSuccess: (actualizado) => {
      void queryClient.invalidateQueries({ queryKey: ["usuarios"] });
      notificarExito(
        actualizado.activo
          ? `Usuario ${actualizado.username} activado.`
          : `Usuario ${actualizado.username} desactivado.`,
      );
      setUsuarioToggleEstado(null);
    },
  });

  const usuarios = consultaUsuarios.data?.resultados ?? [];

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 border-b border-wms-border pb-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-start gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded border border-wms-border bg-wms-surface text-wms-navy-900">
            <Users className="h-5 w-5" aria-hidden="true" />
          </div>
          <div>
            <h1 className="text-xl font-semibold text-wms-ink-900">
              Usuarios y Perfiles
            </h1>
            <p className="mt-0.5 text-sm text-wms-ink-500">
              Administracion de cuentas, roles y estado operativo del equipo.
            </p>
          </div>
        </div>

        <Button
          variant="primary"
          size="sm"
          onClick={() => setModalCrearAbierto(true)}
          iconoIzquierda={<UserPlus className="h-3.5 w-3.5" />}
        >
          Nuevo usuario
        </Button>
      </div>

      <div className="overflow-hidden rounded-md border border-wms-border bg-wms-surface">
        <div className="flex flex-col gap-3 border-b border-wms-border px-4 py-3 lg:flex-row lg:items-center lg:justify-between">
          <div className="relative w-full lg:max-w-sm">
            <Search
              className="pointer-events-none absolute left-2.5 top-2.5 h-4 w-4 text-wms-ink-400"
              aria-hidden="true"
            />
            <TextInput
              type="search"
              value={busqueda}
              onChange={(e) => {
                setBusqueda(e.target.value);
                setPagina(1);
              }}
              placeholder="Buscar por nombre, usuario o correo..."
              aria-label="Buscar usuarios"
              className="pl-8"
            />
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className="w-44">
              <SelectInput
                value={filtroRol}
                aria-label="Filtrar por rol"
                onChange={(e) => {
                  setFiltroRol(e.target.value as RolUsuario | "");
                  setPagina(1);
                }}
              >
                <option value="">Todos los roles</option>
                <option value="ADMINISTRADOR">Administrador</option>
                <option value="SUPERVISOR">Supervisor</option>
                <option value="OPERARIO">Operario</option>
              </SelectInput>
            </div>
            <div className="w-36">
              <SelectInput
                value={filtroEstado}
                aria-label="Filtrar por estado"
                onChange={(e) => {
                  setFiltroEstado(
                    e.target.value as "activo" | "inactivo" | "",
                  );
                  setPagina(1);
                }}
              >
                <option value="">Todos los estados</option>
                <option value="activo">Activos</option>
                <option value="inactivo">Inactivos</option>
              </SelectInput>
            </div>
          </div>
        </div>

        {consultaUsuarios.isLoading ? (
          <LoadingState mensaje="Consultando usuarios registrados..." />
        ) : consultaUsuarios.isError ? (
          <div className="p-4">
            <ErrorState
              mensaje={
                consultaUsuarios.error instanceof ApiClientError
                  ? consultaUsuarios.error.message
                  : "No fue posible consultar el listado de usuarios."
              }
              onReintentar={() => void consultaUsuarios.refetch()}
            />
          </div>
        ) : usuarios.length === 0 ? (
          <EmptyState
            titulo="Sin usuarios para mostrar"
            descripcion="No existen cuentas que coincidan con los filtros seleccionados."
          />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-left text-sm">
                <thead>
                  <tr className="border-b border-wms-border bg-wms-subtle">
                    <th className="px-4 py-2.5 text-[11px] font-semibold uppercase tracking-wider text-wms-ink-700">
                      Nombre completo
                    </th>
                    <th className="px-4 py-2.5 text-[11px] font-semibold uppercase tracking-wider text-wms-ink-700">
                      Usuario
                    </th>
                    <th className="px-4 py-2.5 text-[11px] font-semibold uppercase tracking-wider text-wms-ink-700">
                      Correo
                    </th>
                    <th className="px-4 py-2.5 text-[11px] font-semibold uppercase tracking-wider text-wms-ink-700">
                      Rol
                    </th>
                    <th className="px-4 py-2.5 text-[11px] font-semibold uppercase tracking-wider text-wms-ink-700">
                      Estado
                    </th>
                    <th className="px-4 py-2.5 text-[11px] font-semibold uppercase tracking-wider text-wms-ink-700">
                      Creacion
                    </th>
                    <th className="px-4 py-2.5 text-right text-[11px] font-semibold uppercase tracking-wider text-wms-ink-700">
                      Acciones
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-wms-border">
                  {usuarios.map((usuario) => {
                    const esPropia = usuario.id === usuarioActualId;
                    return (
                      <tr
                        key={usuario.id}
                        className="transition-colors hover:bg-wms-canvas/70"
                      >
                        <td className="px-4 py-2.5 font-medium text-wms-ink-900">
                          {usuario.nombre_completo}
                          {esPropia ? (
                            <span className="ml-2 rounded bg-wms-subtle px-1.5 py-0.5 font-mono text-[10px] text-wms-ink-500">
                              Tu cuenta
                            </span>
                          ) : null}
                        </td>
                        <td className="px-4 py-2.5 font-mono text-xs text-wms-ink-700">
                          {usuario.username}
                        </td>
                        <td className="px-4 py-2.5 text-xs text-wms-ink-700">
                          {usuario.correo}
                        </td>
                        <td className="px-4 py-2.5">
                          <Badge variante={VARIANTE_ROL[usuario.rol.codigo]}>
                            {usuario.rol.codigo}
                          </Badge>
                        </td>
                        <td className="px-4 py-2.5">
                          <Badge
                            variante={usuario.activo ? "operativo" : "incidencia"}
                            punto
                          >
                            {usuario.activo ? "Activo" : "Inactivo"}
                          </Badge>
                        </td>
                        <td className="px-4 py-2.5 font-mono text-xs text-wms-ink-500 tabular-nums">
                          {new Date(usuario.creado_en).toLocaleDateString("es-CO")}
                        </td>
                        <td className="px-4 py-2.5">
                          <div className="flex items-center justify-end gap-1.5">
                            <Button
                              size="sm"
                              variant="secondary"
                              onClick={() => setUsuarioEditando(usuario)}
                              title="Editar datos"
                              iconoIzquierda={<Pencil className="h-3 w-3" />}
                            >
                              Editar
                            </Button>
                            <Button
                              size="sm"
                              variant="secondary"
                              disabled={esPropia}
                              onClick={() => setUsuarioRol(usuario)}
                              title={
                                esPropia
                                  ? "No puedes cambiar tu propio rol"
                                  : "Asignar rol"
                              }
                              iconoIzquierda={<Shield className="h-3 w-3" />}
                            >
                              Rol
                            </Button>
                            <Button
                              size="sm"
                              variant={usuario.activo ? "secondary" : "primary"}
                              disabled={esPropia}
                              onClick={() => setUsuarioToggleEstado(usuario)}
                              title={
                                esPropia
                                  ? "No puedes desactivar tu propia cuenta"
                                  : usuario.activo
                                    ? "Desactivar cuenta"
                                    : "Activar cuenta"
                              }
                              iconoIzquierda={<Power className="h-3 w-3" />}
                            >
                              {usuario.activo ? "Desactivar" : "Activar"}
                            </Button>
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>

            {consultaUsuarios.data ? (
              <ServerPagination
                total={consultaUsuarios.data.total}
                pagina={consultaUsuarios.data.pagina}
                tamanoPagina={consultaUsuarios.data.tamano_pagina}
                totalPaginas={consultaUsuarios.data.total_paginas}
                onCambiarPagina={setPagina}
                onCambiarTamano={(tam) => {
                  setTamanoPagina(tam);
                  setPagina(1);
                }}
              />
            ) : null}
          </>
        )}
      </div>

      <CrearUsuarioModal
        abierto={modalCrearAbierto}
        roles={consultaRoles.data ?? []}
        onCerrar={() => setModalCrearAbierto(false)}
      />

      <EditarUsuarioModal
        usuario={usuarioEditando}
        onCerrar={() => setUsuarioEditando(null)}
      />

      <AsignarRolModal
        usuario={usuarioRol}
        roles={consultaRoles.data ?? []}
        onCerrar={() => setUsuarioRol(null)}
      />

      <Modal
        abierto={Boolean(usuarioToggleEstado)}
        titulo={
          usuarioToggleEstado?.activo
            ? "Confirmar desactivacion de cuenta"
            : "Confirmar activacion de cuenta"
        }
        anchoMaximo="md"
        onCerrar={() => {
          mutacionEstado.reset();
          setUsuarioToggleEstado(null);
        }}
      >
        <div className="space-y-4">
          {mutacionEstado.isError ? (
            <ErrorState
              titulo="No se pudo cambiar el estado"
              mensaje={
                mutacionEstado.error instanceof ApiClientError
                  ? mutacionEstado.error.message
                  : "Intenta nuevamente."
              }
            />
          ) : null}
          <p className="text-xs leading-5 text-wms-ink-700">
            {usuarioToggleEstado?.activo
              ? `El usuario ${usuarioToggleEstado.nombre_completo} (${usuarioToggleEstado.username}) no podra iniciar sesion ni renovar tokens hasta ser reactivado.`
              : `El usuario ${usuarioToggleEstado?.nombre_completo} (${usuarioToggleEstado?.username}) podra iniciar sesion nuevamente.`}
          </p>
          <div className="flex justify-end gap-2 border-t border-wms-border pt-3">
            <Button
              variant="secondary"
              onClick={() => {
                mutacionEstado.reset();
                setUsuarioToggleEstado(null);
              }}
            >
              Cancelar
            </Button>
            <Button
              variant={usuarioToggleEstado?.activo ? "danger" : "primary"}
              cargando={mutacionEstado.isPending}
              onClick={() => {
                if (usuarioToggleEstado) {
                  mutacionEstado.mutate(usuarioToggleEstado);
                }
              }}
            >
              {usuarioToggleEstado?.activo ? "Desactivar" : "Activar"}
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
