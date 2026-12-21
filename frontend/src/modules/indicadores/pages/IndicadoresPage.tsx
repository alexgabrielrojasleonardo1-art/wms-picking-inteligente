import { useQuery } from "@tanstack/react-query";
import { BarChart3 } from "lucide-react";

import { indicadoresService } from "@/shared/api/indicadoresService";
import { ApiClientError } from "@/shared/api/httpClient";
import { Badge } from "@/shared/components/ui/Badge";
import { DataTable, type ColumnaTabla } from "@/shared/components/ui/DataTable";
import { Panel } from "@/shared/components/ui/Panel";
import { ErrorState, LoadingState } from "@/shared/components/ui/StateDisplay";
import type { ProductividadOperario } from "@/shared/types/indicadores";

function errorTexto(error: unknown): string {
  if (error instanceof ApiClientError) return error.message;
  return error instanceof Error ? error.message : "No fue posible cargar productividad.";
}

function tiempo(segundos: number): string {
  if (!segundos) return "—";
  const minutos = Math.round(segundos / 60);
  return minutos < 60 ? `${minutos} min` : `${Math.floor(minutos / 60)} h ${minutos % 60} min`;
}

const columnas: ColumnaTabla<ProductividadOperario>[] = [
  { clave: "operario", encabezado: "Operario", render: (dato) => <div><p className="font-semibold">{dato.nombre}</p><p className="text-xs text-wms-ink-500">{dato.usuario}</p></div> },
  { clave: "ordenes", encabezado: "Órdenes", alineacion: "right", render: (dato) => dato.ordenes_completadas },
  { clave: "tareas", encabezado: "Tareas", alineacion: "right", render: (dato) => dato.tareas_completadas },
  { clave: "lineas", encabezado: "Líneas", alineacion: "right", render: (dato) => dato.lineas_pickeadas },
  { clave: "unidades", encabezado: "Unidades", alineacion: "right", render: (dato) => dato.unidades_pickeadas.toLocaleString("es-PE") },
  { clave: "precision", encabezado: "Precisión", alineacion: "right", render: (dato) => <Badge variante={dato.precision_porcentaje >= 98 ? "operativo" : dato.precision_porcentaje >= 90 ? "acento" : "incidencia"}>{dato.precision_porcentaje.toFixed(1)}%</Badge> },
  { clave: "tiempo", encabezado: "Tiempo promedio", alineacion: "right", render: (dato) => tiempo(dato.tiempo_promedio_segundos) },
];

export function IndicadoresPage() {
  const consulta = useQuery({ queryKey: ["indicadores", "productividad", 30], queryFn: () => indicadoresService.obtenerProductividad(30) });
  if (consulta.isLoading) return <LoadingState mensaje="Calculando actividad de picking…" />;
  if (consulta.error) return <ErrorState mensaje={errorTexto(consulta.error)} onReintentar={() => void consulta.refetch()} />;
  const datos = consulta.data;
  if (!datos) return null;

  return (
    <section className="space-y-4">
      <header><p className="text-xs font-semibold uppercase tracking-[0.14em] text-wms-ink-500">Rendimiento operativo · últimos 30 días</p><h1 className="mt-1 text-xl font-semibold text-wms-ink-900">Productividad de picking</h1><p className="mt-1 text-sm text-wms-ink-500">Métricas calculadas con tareas y confirmaciones registradas entre {datos.fecha_inicio} y {datos.fecha_fin}.</p></header>
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <Panel><p className="text-xs text-wms-ink-500">Órdenes completadas</p><p className="mt-1 font-mono text-2xl font-semibold">{datos.ordenes_completadas}</p></Panel>
        <Panel><p className="text-xs text-wms-ink-500">Tareas cerradas</p><p className="mt-1 font-mono text-2xl font-semibold">{datos.tareas_completadas}</p></Panel>
        <Panel><p className="text-xs text-wms-ink-500">Líneas preparadas</p><p className="mt-1 font-mono text-2xl font-semibold">{datos.lineas_pickeadas}</p></Panel>
        <Panel><p className="text-xs text-wms-ink-500">Precisión de picking</p><p className="mt-1 font-mono text-2xl font-semibold">{datos.precision_porcentaje.toFixed(1)}%</p></Panel>
      </div>
      <Panel titulo="Comparación por operario" subtitulo="Solo se incluyen tareas completadas dentro del periodo.">
        <DataTable datos={datos.operarios ?? []} columnas={columnas} obtenerClaveFila={(fila) => fila.operario_id} tituloVacio="Sin tareas completadas" descripcionVacia="Los resultados aparecerán cuando se completen tareas de picking." />
      </Panel>
      <Panel titulo="Actividad diaria" subtitulo="Órdenes y tareas completadas cada día.">
        {datos.diario.length ? <div className="overflow-x-auto"><table className="w-full text-left text-sm"><thead><tr className="border-b border-wms-border text-xs uppercase text-wms-ink-500"><th className="px-3 py-2">Fecha</th><th className="px-3 py-2 text-right">Órdenes</th><th className="px-3 py-2 text-right">Tareas</th></tr></thead><tbody className="divide-y divide-wms-border">{datos.diario.map((item) => <tr key={item.fecha}><td className="px-3 py-2">{item.fecha}</td><td className="px-3 py-2 text-right tabular-nums">{item.ordenes}</td><td className="px-3 py-2 text-right tabular-nums">{item.tareas}</td></tr>)}</tbody></table></div> : <div className="py-6 text-center text-sm text-wms-ink-500"><BarChart3 className="mx-auto mb-2 h-5 w-5" />Aún no hay actividad en el periodo.</div>}
      </Panel>
    </section>
  );
}
