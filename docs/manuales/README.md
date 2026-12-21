# Manuales Operativos y de Usuario

## Crear el primer usuario Administrador (sin credenciales en el repositorio)

Una vez levantados los servicios Docker (`docker compose up -d`), ejecuta cualquiera de estas dos opciones:

### Opción 1 (recomendada): comando interactivo `crear_administrador`

```powershell
docker compose exec backend python manage.py crear_administrador
```

El comando solicitará de forma interactiva:
- Username
- Correo electrónico
- Nombres y apellidos
- Contraseña y confirmación (entrada oculta, validada por Django)

También admite variables de entorno temporales (`ADMIN_USERNAME`, `ADMIN_EMAIL`, `ADMIN_NOMBRES`, `ADMIN_APELLIDOS`, `ADMIN_PASSWORD`) sin guardarlas en archivos del repositorio.

### Opción 2: comando nativo `createsuperuser`

```powershell
docker compose exec backend python manage.py createsuperuser
```

## Perfiles de acceso

- **Administrador:** Gestión completa de usuarios, roles, configuración y acceso a todos los módulos.
- **Supervisor:** Acceso a módulos operativos (almacenes, inventario, órdenes, picking individual/batch/por zonas, consolidación, operarios, indicadores, reportes). Sin acceso a administración de usuarios ni roles.
- **Operario:** Acceso exclusivo a `Mi tarea actual`, `Mis tareas`, `Mi productividad` y `Mi perfil`.

## Flujo operativo de Zone Picking y Consolidación

1. En **Almacenes → Detalle del almacén**, el administrador registra las zonas operativas necesarias y en el **Mapa de ubicaciones** asigna cada ubicación física a su zona.
2. En **Picking**, el supervisor o administrador selecciona una o varias órdenes pendientes del mismo almacén, activa **Dividir en tareas independientes por zona** y asigna un operario disponible por cada zona.
3. Cada operario ejecuta su tarea zonal de forma independiente en **Mi tarea actual**. Al confirmarse todas las zonas de una orden sin faltantes, el pedido aparece listo en **Consolidación de pedidos por zona** y genera su despacho `PREPARADO` en **Despachos**.
4. Una tarea `ASIGNADA` puede reasignarse directamente a otro operario disponible o cancelarse liberando únicamente sus reservas pendientes para permitir replanificación parcial.

## Guía de preparación para demostración académica

1. **Verificar contenedores y migraciones:**
   ```powershell
   docker compose up -d --build
   docker compose exec backend python manage.py migrate --noinput
   ```
2. **Cargar datos de ejemplo no destructivos (`ALM001`):**
   ```powershell
   docker compose exec backend python manage.py cargar_demo_wms
   ```
   Siembra de forma idempotente (sin modificar usuarios existentes ni la topología base de `ALM001`): zonas `Z-NORTE` y `Z-SUR`, categorías `CAT001`–`CAT003`, catálogo `ELE001`, `ELE002`, `HER001`, `HER002`, `EMB001`, lotes FEFO/FIFO, stock inicial, clientes `CLI-001` / `CLI-002`, una recepción en `BORRADOR` (`GR-DEMO-2026`) y dos órdenes pendientes (`PED-DEMO-001`, `PED-DEMO-002`).
3. **Secuencia recomendada de demostración en vivo:**
   - **Administrador:** revisar Dashboard, Mapa del almacén (`/almacenes/mapa`), confirmar la recepción en borrador (`/inventario/recepciones`) y validar en **Usuarios y perfiles** que existan tantos operarios activos como zonas paralelas se deseen asignar simultáneamente.
   - **Supervisor:** registrar o revisar órdenes (`/ordenes`), planificar picking individual, por lote (*batch*) o dividido por zonas (`/picking`), observar la consolidación por orden y confirmar la salida en **Despachos** (`/despachos`), además de consultar **Indicadores** (`/indicadores`) y **Reportes** (`/reportes`).
   - **Operario:** iniciar sesión con su cuenta de piso, ejecutar **Mi tarea actual** (`/operario/tarea-actual`), iniciar recorrido, confirmar cantidades (o registrar discrepancia con observación obligatoria) y revisar **Mis tareas** y **Mi productividad**.
