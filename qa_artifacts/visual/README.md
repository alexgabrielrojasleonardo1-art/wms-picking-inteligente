# Evidencia QA visual WMS

Pruebas con Playwright Core 1.57.0 de la caché local de Codex y Chrome instalado. Se usó una base PostgreSQL independiente `wms_visual_qa`, creada solo para este recorrido y eliminada al terminar. Las capturas se conservan; no incluyen credenciales.

## Administrador

- `admin-dashboard.png`
- `admin-usuarios.png`
- `admin-almacenes.png`
- `admin-ubicaciones.png`
- `admin-productos.png`
- `admin-inventario.png`
- `admin-orden-form.png`, `admin-orden-creada.png`
- `admin-picking-final.png`
- `qa_admin-operarios.png`
- `admin-indicadores.png`
- `admin-reportes-tareas.png`, `admin-reportes-discrepancias.png`
- `admin-ordenes-mobile.png`

## Supervisor

- `qa_supervisor-ordenes.png`
- `qa_supervisor-picking.png`
- `qa_supervisor-operarios.png`
- `qa_supervisor-indicadores.png`
- `qa_supervisor-reportes.png`
- `qa_supervisor-usuarios-denegado.png`
- `supervisor-picking-mobile.png`

## Operario

- `operario-tarea-asignada.png`
- `operario-discrepancia-form.png`
- `operario-tarea-finalizada.png`
- `operario-historial.png`
- `qa_operario1-tarea-actual.png`, `qa_operario1-mis-tareas.png`, `qa_operario1-productividad.png`
- `qa_operario1-picking-denegado.png`
- `operario-tarea-mobile.png`

## Resultados

- El administrador creó cliente y orden por el formulario, planificó picking y revisó rutas.
- El supervisor consultó las pantallas permitidas y asignó la tarea restante desde Picking.
- El operario inició la tarea, confirmó cantidad parcial con observación y completó la cantidad restante en una segunda tarea.
- Indicadores y reporte reflejaron las operaciones. La exportación CSV se descargó como `reporte-discrepancias.csv`.
- La matriz de rutas no encontró excepciones JavaScript ni respuestas API fallidas tras autenticarse. La petición inicial de renovación de sesión sin cookie devolvió el 401 esperado en `/auth/token/refresh/`.
- En 390 px, Picking y tarea actual tuvieron `document.scrollWidth = 390` (sin desbordamiento horizontal).
- Supervisor no pudo abrir Usuarios y el operario no pudo abrir el planificador (403 visual del guard de ruta).
