import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Download } from "lucide-react";

import { httpClient } from "@/shared/api/httpClient";
import { serializarCsv } from "@/shared/api/serializarCsv.mjs";
import { Button } from "@/shared/components/ui/Button";
import { DataTable, type ColumnaTabla } from "@/shared/components/ui/DataTable";
import { Panel } from "@/shared/components/ui/Panel";
import { ErrorState, LoadingState } from "@/shared/components/ui/StateDisplay";

type TipoReporte = "tareas" | "discrepancias" | "movimientos" | "productividad";
type Fila = Record<string, string | number | null>;
type Operario = { id: string; nombre_completo: string; username: string };
const CLAVE_FILTROS = "wms:reportes:filtros";

function leerFiltrosGuardados(): { tipo: TipoReporte; desde: string; hasta: string; estado: string; operarioId: string } {
  const inicial = { tipo: "tareas" as TipoReporte, desde: "", hasta: "", estado: "", operarioId: "" };
  try {
    const guardados = JSON.parse(localStorage.getItem(CLAVE_FILTROS) ?? "null");
    if (!guardados || typeof guardados !== "object") return inicial;
    return {
      tipo: ["tareas", "discrepancias", "movimientos", "productividad"].includes(guardados.tipo) ? guardados.tipo : inicial.tipo,
      desde: typeof guardados.desde === "string" ? guardados.desde : inicial.desde,
      hasta: typeof guardados.hasta === "string" ? guardados.hasta : inicial.hasta,
      estado: typeof guardados.estado === "string" ? guardados.estado : inicial.estado,
      operarioId: typeof guardados.operarioId === "string" ? guardados.operarioId : inicial.operarioId,
    };
  } catch {
    return inicial;
  }
}

const COLUMNAS: Record<TipoReporte, ColumnaTabla<Fila>[]> = {
  tareas: [
    { clave: "orden", encabezado: "Orden", render: (f) => String(f.numero_orden ?? "—") },
    { clave: "operario", encabezado: "Operario", render: (f) => String(f.operario ?? "—") },
    { clave: "estado", encabezado: "Estado", render: (f) => String(f.estado ?? "—") },
    { clave: "fecha", encabezado: "Asignada", render: (f) => String(f.fecha_asignacion ?? "—") },
    { clave: "lineas", encabezado: "Líneas", alineacion: "right", render: (f) => Number(f.lineas ?? 0) },
    { clave: "faltas", encabezado: "Discrepancias", alineacion: "right", render: (f) => Number(f.discrepancias ?? 0) },
  ],
  discrepancias: [
    { clave: "orden", encabezado: "Orden", render: (f) => String(f.numero_orden ?? "—") },
    { clave: "producto", encabezado: "Producto", render: (f) => `${String(f.sku ?? "")} · ${String(f.producto ?? "")}` },
    { clave: "ubicacion", encabezado: "Ubicación", render: (f) => String(f.ubicacion ?? "—") },
    { clave: "cantidades", encabezado: "Asignado / confirmado", alineacion: "right", render: (f) => `${String(f.cantidad_asignada ?? 0)} / ${String(f.cantidad_confirmada ?? 0)}` },
    { clave: "observacion", encabezado: "Observación", render: (f) => String(f.observacion ?? "—") },
  ],
  movimientos: [
    { clave: "fecha", encabezado: "Fecha", render: (f) => String(f.fecha ?? "—") },
    { clave: "tipo", encabezado: "Tipo", render: (f) => String(f.tipo ?? "—") },
    { clave: "producto", encabezado: "Producto", render: (f) => `${String(f.sku ?? "")} · ${String(f.producto ?? "")}` },
    { clave: "cantidad", encabezado: "Cantidad", alineacion: "right", render: (f) => String(f.cantidad ?? 0) },
    { clave: "motivo", encabezado: "Motivo", render: (f) => String(f.motivo ?? "—") },
  ],
  productividad: [
    { clave: "operario", encabezado: "Operario", render: (f) => String(f.nombre ?? f.usuario ?? "Resumen") },
    { clave: "tareas", encabezado: "Tareas", alineacion: "right", render: (f) => Number(f.tareas_completadas ?? 0) },
    { clave: "ordenes", encabezado: "Ordenes", alineacion: "right", render: (f) => Number(f.ordenes_completadas ?? 0) },
    { clave: "unidades", encabezado: "Unidades", alineacion: "right", render: (f) => Number(f.unidades_pickeadas ?? 0) },
    { clave: "precision", encabezado: "Precision", alineacion: "right", render: (f) => `${Number(f.precision_porcentaje ?? 0)}%` },
    { clave: "tiempo", encabezado: "Tiempo medio (s)", alineacion: "right", render: (f) => Number(f.tiempo_promedio_segundos ?? 0) },
    { clave: "distancia", encabezado: "Distancia proxy", alineacion: "right", render: (f) => Number(f.distancia_promedio_m ?? 0) },
  ],
};

const TITULOS: Record<TipoReporte, string> = {
  tareas: "Historial de tareas", discrepancias: "Discrepancias de picking", movimientos: "Movimientos de inventario",
  productividad: "Productividad",
};

export function ReportesPage() {
  const [filtrosGuardados] = useState(leerFiltrosGuardados);
  const [tipo, setTipo] = useState<TipoReporte>(filtrosGuardados.tipo);
  const [desde, setDesde] = useState(filtrosGuardados.desde);
  const [hasta, setHasta] = useState(filtrosGuardados.hasta);
  const [estado, setEstado] = useState(filtrosGuardados.estado);
  const [operarioId, setOperarioId] = useState(filtrosGuardados.operarioId);
  useEffect(() => {
    localStorage.setItem(CLAVE_FILTROS, JSON.stringify({ tipo, desde, hasta, estado, operarioId }));
  }, [tipo, desde, hasta, estado, operarioId]);
  const operarios = useQuery({
    queryKey: ["reportes", "operarios"],
    queryFn: async () => (await httpClient.get<Operario[]>("/operarios/disponibles/")).data,
    enabled: tipo !== "movimientos",
  });
  const consulta = useQuery({
    queryKey: ["reportes", tipo, desde, hasta, estado, operarioId],
    queryFn: async () => {
      if (tipo === "productividad") {
        const { data } = desde && hasta
          ? await httpClient.get<{ operarios?: Fila[]; [key: string]: unknown }>("/indicadores/periodo/", {
              params: { fecha_inicio: desde, fecha_fin: hasta },
            })
          : await httpClient.get<{ operarios?: Fila[]; [key: string]: unknown }>("/indicadores/productividad/", {
              params: { dias: 30 },
            });
        const filas = data.operarios ?? [data as Fila];
        return operarioId ? filas.filter((fila) => fila.operario_id === operarioId) : filas;
      }
      const { data } = await httpClient.get<Fila[]>(`/reportes/${tipo}/`, {
        params: {
          ...(desde ? { fecha_inicio: desde } : {}),
          ...(hasta ? { fecha_fin: hasta } : {}),
          ...(tipo === "tareas" && estado ? { estado } : {}),
          ...(tipo !== "movimientos" && operarioId ? { operario_id: operarioId } : {}),
        },
      });
      return data;
    },
  });

  const exportar = () => {
    const filas = consulta.data ?? [];
    if (!filas.length) return;
    const csv = serializarCsv(filas);
    const url = URL.createObjectURL(new Blob(["\uFEFF", csv], { type: "text/csv;charset=utf-8" }));
    const enlace = document.createElement("a");
    enlace.href = url;
    enlace.download = `reporte-${tipo}.csv`;
    enlace.click();
    URL.revokeObjectURL(url);
  };

  if (consulta.isLoading) return <LoadingState mensaje="Cargando reporte operativo…" />;
  if (consulta.error) return <ErrorState mensaje={consulta.error instanceof Error ? consulta.error.message : "No fue posible cargar el reporte."} onReintentar={() => void consulta.refetch()} />;

  return (
    <section className="space-y-4">
      <header><p className="text-xs font-semibold uppercase tracking-[0.14em] text-wms-ink-500">Trazabilidad · Operación</p><h1 className="mt-1 text-xl font-semibold text-wms-ink-900">Reportes</h1><p className="mt-1 text-sm text-wms-ink-500">Consulta tareas, discrepancias y movimientos registrados en almacén.</p></header>
      <Panel>
        <div className="flex flex-wrap gap-2" role="tablist" aria-label="Tipo de reporte">
          {(Object.keys(TITULOS) as TipoReporte[]).map((opcion) => <Button key={opcion} variant={tipo === opcion ? "primary" : "secondary"} onClick={() => {
            setTipo(opcion);
            if (opcion === "productividad" && (!desde || !hasta)) {
              const fin = new Date();
              const inicio = new Date(fin);
              inicio.setDate(inicio.getDate() - 29);
              const formato = (fecha: Date) => `${fecha.getFullYear()}-${String(fecha.getMonth() + 1).padStart(2, "0")}-${String(fecha.getDate()).padStart(2, "0")}`;
              setDesde(formato(inicio));
              setHasta(formato(fin));
            }
          }}>{TITULOS[opcion]}</Button>)}
        </div>
        <div className="mt-4 flex flex-wrap items-end gap-3">
          <label className="text-xs text-wms-ink-500">Desde<input className="mt-1 block h-9 rounded border border-wms-border px-2 text-sm text-wms-ink-900" type="date" value={desde} onChange={(e) => setDesde(e.target.value)} /></label>
          <label className="text-xs text-wms-ink-500">Hasta<input className="mt-1 block h-9 rounded border border-wms-border px-2 text-sm text-wms-ink-900" type="date" value={hasta} onChange={(e) => setHasta(e.target.value)} /></label>
          {tipo === "tareas" && <label className="text-xs text-wms-ink-500">Estado<select className="mt-1 block h-9 min-w-36 rounded border border-wms-border bg-white px-2 text-sm text-wms-ink-900" value={estado} onChange={(e) => setEstado(e.target.value)}><option value="">Todos</option>{["ASIGNADA", "EN_CURSO", "COMPLETADA", "CANCELADA"].map((valor) => <option key={valor} value={valor}>{valor.replaceAll("_", " ")}</option>)}</select></label>}
          {tipo !== "movimientos" && <label className="text-xs text-wms-ink-500">Operario<select className="mt-1 block h-9 min-w-40 rounded border border-wms-border bg-white px-2 text-sm text-wms-ink-900" value={operarioId} onChange={(e) => setOperarioId(e.target.value)}><option value="">Todos</option>{(operarios.data ?? []).map((operario) => <option key={operario.id} value={operario.id}>{operario.nombre_completo || operario.username}</option>)}</select></label>}
          <Button onClick={exportar} disabled={!consulta.data?.length} iconoIzquierda={<Download className="h-3.5 w-3.5" />}>Exportar CSV</Button>
        </div>
      </Panel>
      <Panel titulo={TITULOS[tipo]} subtitulo={`${consulta.data?.length ?? 0} registros`}>
        <DataTable datos={consulta.data ?? []} columnas={COLUMNAS[tipo]} obtenerClaveFila={(fila) => String(fila.id ?? fila.tarea_id ?? fila.operario_id ?? `${fila.fecha ?? ""}-${fila.sku ?? ""}-${fila.numero_orden ?? ""}-${fila.nombre ?? ""}`)} tituloVacio="Sin registros" descripcionVacia="Prueba con otro periodo o revisa cuando se registren operaciones." />
      </Panel>
    </section>
  );
}
