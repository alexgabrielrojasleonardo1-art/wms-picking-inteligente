import { useQuery } from "@tanstack/react-query";
import { ClipboardList, UserCheck } from "lucide-react";
import { Link } from "react-router-dom";

import { pickingService } from "@/shared/api/pickingService";
import { usuariosService } from "@/shared/api/usuariosService";
import { ApiClientError } from "@/shared/api/httpClient";
import { Badge } from "@/shared/components/ui/Badge";
import { Button } from "@/shared/components/ui/Button";
import { DataTable, type ColumnaTabla } from "@/shared/components/ui/DataTable";
import { Panel } from "@/shared/components/ui/Panel";
import { ErrorState, LoadingState } from "@/shared/components/ui/StateDisplay";

interface OperarioVista {
  id: string;
  usuario: string;
  nombre: string;
  tarea: string;
  estado: string;
}

function errorTexto(error: unknown): string {
  if (error instanceof ApiClientError) return error.message;
  return error instanceof Error ? error.message : "No fue posible consultar operarios.";
}

const columnas: ColumnaTabla<OperarioVista>[] = [
  { clave: "operario", encabezado: "Operario", render: (fila) => <div><p className="font-semibold">{fila.nombre}</p><p className="text-xs text-wms-ink-500">{fila.usuario}</p></div> },
  { clave: "tarea", encabezado: "Tarea activa", render: (fila) => fila.tarea || "Sin tarea asignada" },
  { clave: "estado", encabezado: "Disponibilidad", render: (fila) => <Badge variante={fila.estado === "Libre" ? "operativo" : "acento"}>{fila.estado}</Badge> },
];

export function OperariosPage() {
  const operarios = useQuery({ queryKey: ["picking", "operarios-disponibles"], queryFn: usuariosService.listarOperariosDisponibles });
  const tareas = useQuery({ queryKey: ["picking", "tareas"], queryFn: () => pickingService.listar() });
  if (operarios.isLoading || tareas.isLoading) return <LoadingState mensaje="Cargando disponibilidad de operarios…" />;
  const error = operarios.error ?? tareas.error;
  if (error) return <ErrorState mensaje={errorTexto(error)} onReintentar={() => { void operarios.refetch(); void tareas.refetch(); }} />;

  const activas = new Map((tareas.data ?? []).filter((tarea) => ["ASIGNADA", "EN_CURSO"].includes(tarea.estado)).map((tarea) => [tarea.operario_id, tarea]));
  const filas = (operarios.data ?? []).map((operario) => {
    const tarea = activas.get(operario.id);
    const ordenesTexto = tarea ? (tarea.ordenes?.map((o) => o.numero).join(", ") || tarea.numero_orden) : "";
    const descripcionTarea = tarea ? `${ordenesTexto}${tarea.zona_codigo ? ` · ${tarea.zona_codigo}` : ""}` : "";
    return { id: operario.id, usuario: operario.username, nombre: operario.nombre_completo, tarea: descripcionTarea, estado: tarea ? (tarea.estado === "EN_CURSO" ? "En curso" : "Asignada") : "Libre" };
  });
  const ocupados = filas.filter((fila) => fila.tarea).length;

  return (
    <section className="space-y-4">
      <header className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div><p className="text-xs font-semibold uppercase tracking-[0.14em] text-wms-ink-500">Productividad · disponibilidad</p><h1 className="mt-1 text-xl font-semibold text-wms-ink-900">Operarios</h1><p className="mt-1 text-sm text-wms-ink-500">Estado de tareas activas para los operarios habilitados.</p></div>
        <Link to="/picking"><Button variant="primary" iconoIzquierda={<ClipboardList className="h-4 w-4" />}>Planificar picking</Button></Link>
      </header>
      <div className="grid gap-3 sm:grid-cols-3">
        <Panel><p className="text-xs text-wms-ink-500">Operarios activos</p><p className="mt-1 font-mono text-2xl font-semibold">{filas.length}</p></Panel>
        <Panel><p className="text-xs text-wms-ink-500">Con tarea asignada</p><p className="mt-1 font-mono text-2xl font-semibold">{ocupados}</p></Panel>
        <Panel><p className="text-xs text-wms-ink-500">Disponibles</p><p className="mt-1 font-mono text-2xl font-semibold">{filas.length - ocupados}</p></Panel>
      </div>
      <Panel titulo="Disponibilidad de operarios" subtitulo="Una persona puede tener como máximo una tarea activa.">
        <DataTable datos={filas} columnas={columnas} obtenerClaveFila={(fila) => fila.id} tituloVacio="No hay operarios activos" descripcionVacia="Crea o activa una cuenta con rol Operario desde Usuarios y perfiles." />
      </Panel>
      {!filas.length ? <div className="sr-only"><UserCheck /></div> : null}
    </section>
  );
}
