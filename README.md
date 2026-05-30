# Proyecto 3 - Base de Datos

Aplicacion web para manejar inventario y ventas de una tienda. Esta entrega agrega seguridad con roles definidos en el DBMS, procedimientos almacenados, sesiones de usuario y operaciones CRUD hechas con ORM.

## Levantar el proyecto

1. Crear el archivo `.env` a partir de `.env.example`.
2. Ejecutar:

```bash
docker compose up --build
```

3. Abrir la aplicacion en:

```text
http://localhost:5000
```

Credenciales de la base de datos para calificacion:

```text
usuario: proy3
contrasena: secret
base: tienda_proyecto3
```

## Usuarios de prueba

Todos usan la contrasena `secret`.

| Usuario | Rol de aplicacion | Rol DBMS relacionado |
| --- | --- | --- |
| `admin` | Administrador | `rol_admin` |
| `inventario` | Inventario | `rol_inventario` |
| `ventas` | Ventas | `rol_ventas` |
| `reportes` | Reportes | `rol_reportes` |
| `auditor` | Auditor | `rol_auditor` |

## Puntos principales de la entrega

Los 5 roles de MySQL estan definidos con `CREATE ROLE`, `GRANT` y `REVOKE` en `db/init/01_schema_roles_procedures.sql`.

La documentacion de permisos esta en `docs/roles.md`.

La aplicacion tiene login/logout con sesion de Flask. Las rutas revisan el rol autenticado antes de mostrar pantallas de ventas, inventario, proveedores o reportes.

Los procedimientos almacenados invocados desde el backend son:

| Procedimiento | Uso |
| --- | --- |
| `sp_crear_producto` | Crea producto y movimiento inicial. Tiene parametros `OUT` y manejo de excepciones. |
| `sp_actualizar_precio` | Actualiza precio de producto. |
| `sp_ajustar_stock` | Registra ajustes de inventario. |
| `sp_registrar_venta` | Registra venta, detalle y descuento de stock con `START TRANSACTION`, `COMMIT` y `ROLLBACK`. |
| `sp_reporte_ventas_categoria` | Devuelve ventas agrupadas por categoria. |
| `sp_productos_bajo_stock` | Devuelve productos que estan en minimo o por debajo. |

El ORM usado es SQLAlchemy. Se usa para consultar productos, autenticar usuarios, crear/editar clientes, crear proveedores y leer ventas recientes.

## Rama de entrega

El proyecto debe evaluarse en la rama:

```text
proyecto-3
```
