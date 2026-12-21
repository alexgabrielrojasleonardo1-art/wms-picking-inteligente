import { lazy, Suspense } from "react";
import { FileQuestion } from "lucide-react";
import { Link, Route, Routes } from "react-router-dom";

import { ProtectedRoute } from "@/app/router/ProtectedRoute";
import { obtenerRutaInicialPorRol } from "@/app/router/navigation";
import { useAuthStore } from "@/app/store/useAuthStore";
import { AppShell } from "@/shared/components/layout/AppShell";
import { Panel } from "@/shared/components/ui/Panel";
import { EmptyState, LoadingState } from "@/shared/components/ui/StateDisplay";

const InicioPlataformaPage = lazy(() => import("@/modules/sistema/pages/InicioPlataformaPage").then((m) => ({ default: m.InicioPlataformaPage })));
const AlmacenDetallePage = lazy(() => import("@/modules/almacenes/pages/AlmacenDetallePage").then((m) => ({ default: m.AlmacenDetallePage })));
const AlmacenesPage = lazy(() => import("@/modules/almacenes/pages/AlmacenesPage").then((m) => ({ default: m.AlmacenesPage })));
const MapaUbicacionesPage = lazy(() => import("@/modules/almacenes/pages/MapaUbicacionesPage").then((m) => ({ default: m.MapaUbicacionesPage })));
const UsuariosPage = lazy(() => import("@/modules/usuarios/pages/UsuariosPage").then((m) => ({ default: m.UsuariosPage })));
const AccesoPage = lazy(() => import("@/modules/usuarios/pages/AccesoPage").then((m) => ({ default: m.AccesoPage })));
const PerfilPage = lazy(() => import("@/modules/usuarios/pages/PerfilPage").then((m) => ({ default: m.PerfilPage })));
const InventarioPage = lazy(() => import("@/modules/inventario/pages/InventarioPage").then((m) => ({ default: m.InventarioPage })));
const ProductosPage = lazy(() => import("@/modules/inventario/pages/ProductosPage").then((m) => ({ default: m.ProductosPage })));
const ProductoDetallePage = lazy(() => import("@/modules/inventario/pages/ProductoDetallePage").then((m) => ({ default: m.ProductoDetallePage })));
const CategoriasPage = lazy(() => import("@/modules/inventario/pages/CategoriasPage").then((m) => ({ default: m.CategoriasPage })));
const LotesPage = lazy(() => import("@/modules/inventario/pages/LotesPage").then((m) => ({ default: m.LotesPage })));
const ExistenciasPage = lazy(() => import("@/modules/inventario/pages/ExistenciasPage").then((m) => ({ default: m.ExistenciasPage })));
const MovimientosPage = lazy(() => import("@/modules/inventario/pages/MovimientosPage").then((m) => ({ default: m.MovimientosPage })));
const RecepcionesPage = lazy(() => import("@/modules/inventario/pages/RecepcionesPage").then((m) => ({ default: m.RecepcionesPage })));
const OrdenesPage = lazy(() => import("@/modules/ordenes/pages/OrdenesPage").then((m) => ({ default: m.OrdenesPage })));
const DespachosPage = lazy(() => import("@/modules/ordenes/pages/DespachosPage").then((m) => ({ default: m.DespachosPage })));
const PickingPage = lazy(() => import("@/modules/picking/pages/PickingPage").then((m) => ({ default: m.PickingPage })));
const OperariosPage = lazy(() => import("@/modules/operarios/pages/OperariosPage").then((m) => ({ default: m.OperariosPage })));
const IndicadoresPage = lazy(() => import("@/modules/indicadores/pages/IndicadoresPage").then((m) => ({ default: m.IndicadoresPage })));
const ReportesPage = lazy(() => import("@/modules/reportes/pages/ReportesPage").then((m) => ({ default: m.ReportesPage })));
const MiProductividadPage = lazy(() => import("@/modules/operarios/pages/OperarioVistasPage").then((m) => ({ default: m.MiProductividadPage })));
const MiTareaActualPage = lazy(() => import("@/modules/operarios/pages/OperarioVistasPage").then((m) => ({ default: m.MiTareaActualPage })));
const MisTareasPage = lazy(() => import("@/modules/operarios/pages/OperarioVistasPage").then((m) => ({ default: m.MisTareasPage })));

function RutaNoEncontradaPage() {
  const rol = useAuthStore((state) => state.rolVisual);
  return (
    <Panel>
      <EmptyState
        titulo="Ruta no encontrada"
        descripcion="La vista solicitada no existe dentro de la navegacion actual del sistema."
        icono={<FileQuestion className="h-5 w-5" aria-hidden="true" />}
        accion={
          <Link
            to={obtenerRutaInicialPorRol(rol)}
            className="inline-flex h-8 items-center rounded border border-wms-navy-900 bg-wms-navy-900 px-3 text-xs font-medium text-white hover:bg-wms-navy-700"
          >
            Volver a mi inicio
          </Link>
        }
      />
    </Panel>
  );
}

export function AppRouter() {
  return (
    <Suspense fallback={<LoadingState mensaje="Cargando vista…" />}>
    <Routes>
      <Route path="/acceso" element={<AccesoPage />} />

      <Route
        path="/*"
        element={
          <ProtectedRoute>
            <AppShell>
              <Routes>
                <Route
                  path="/"
                  element={
                    <ProtectedRoute
                      rolesPermitidos={["ADMINISTRADOR", "SUPERVISOR"]}
                    >
                      <InicioPlataformaPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/usuarios"
                  element={
                    <ProtectedRoute rolesPermitidos={["ADMINISTRADOR"]}>
                      <UsuariosPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/almacenes"
                  element={
                    <ProtectedRoute
                      rolesPermitidos={["ADMINISTRADOR", "SUPERVISOR"]}
                    >
                      <AlmacenesPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/almacenes/mapa"
                  element={
                    <ProtectedRoute
                      rolesPermitidos={["ADMINISTRADOR", "SUPERVISOR"]}
                    >
                      <MapaUbicacionesPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/almacenes/:almacenId"
                  element={
                    <ProtectedRoute
                      rolesPermitidos={["ADMINISTRADOR", "SUPERVISOR"]}
                    >
                      <AlmacenDetallePage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/almacenes/:almacenId/mapa"
                  element={
                    <ProtectedRoute
                      rolesPermitidos={["ADMINISTRADOR", "SUPERVISOR"]}
                    >
                      <MapaUbicacionesPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/inventario"
                  element={
                    <ProtectedRoute
                      rolesPermitidos={["ADMINISTRADOR", "SUPERVISOR"]}
                    >
                      <InventarioPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/inventario/productos"
                  element={
                    <ProtectedRoute
                      rolesPermitidos={["ADMINISTRADOR", "SUPERVISOR"]}
                    >
                      <ProductosPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/inventario/productos/:productoId"
                  element={
                    <ProtectedRoute
                      rolesPermitidos={["ADMINISTRADOR", "SUPERVISOR"]}
                    >
                      <ProductoDetallePage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/inventario/categorias"
                  element={
                    <ProtectedRoute
                      rolesPermitidos={["ADMINISTRADOR", "SUPERVISOR"]}
                    >
                      <CategoriasPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/inventario/lotes"
                  element={
                    <ProtectedRoute
                      rolesPermitidos={["ADMINISTRADOR", "SUPERVISOR"]}
                    >
                      <LotesPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/inventario/existencias"
                  element={
                    <ProtectedRoute
                      rolesPermitidos={["ADMINISTRADOR", "SUPERVISOR"]}
                    >
                      <ExistenciasPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/inventario/movimientos"
                  element={
                    <ProtectedRoute
                      rolesPermitidos={["ADMINISTRADOR", "SUPERVISOR"]}
                    >
                      <MovimientosPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/inventario/recepciones"
                  element={
                    <ProtectedRoute rolesPermitidos={["ADMINISTRADOR", "SUPERVISOR"]}>
                      <RecepcionesPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/ordenes"
                  element={
                    <ProtectedRoute
                      rolesPermitidos={["ADMINISTRADOR", "SUPERVISOR"]}
                    >
                      <OrdenesPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/despachos"
                  element={
                    <ProtectedRoute rolesPermitidos={["ADMINISTRADOR", "SUPERVISOR"]}>
                      <DespachosPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/picking"
                  element={
                    <ProtectedRoute
                      rolesPermitidos={["ADMINISTRADOR", "SUPERVISOR"]}
                    >
                      <PickingPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/operarios"
                  element={
                    <ProtectedRoute
                      rolesPermitidos={["ADMINISTRADOR", "SUPERVISOR"]}
                    >
                      <OperariosPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/indicadores"
                  element={
                    <ProtectedRoute
                      rolesPermitidos={["ADMINISTRADOR", "SUPERVISOR"]}
                    >
                      <IndicadoresPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/reportes"
                  element={
                    <ProtectedRoute
                      rolesPermitidos={["ADMINISTRADOR", "SUPERVISOR"]}
                    >
                      <ReportesPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/operario/tarea-actual"
                  element={
                    <ProtectedRoute rolesPermitidos={["OPERARIO"]}>
                      <MiTareaActualPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/operario/mis-tareas"
                  element={
                    <ProtectedRoute rolesPermitidos={["OPERARIO"]}>
                      <MisTareasPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/operario/productividad"
                  element={
                    <ProtectedRoute rolesPermitidos={["OPERARIO"]}>
                      <MiProductividadPage />
                    </ProtectedRoute>
                  }
                />
                <Route path="/perfil" element={<PerfilPage />} />
                <Route path="*" element={<RutaNoEncontradaPage />} />
              </Routes>
            </AppShell>
          </ProtectedRoute>
        }
      />
    </Routes>
    </Suspense>
  );
}
