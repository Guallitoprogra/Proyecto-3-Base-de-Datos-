# Esquema de roles

Los roles se crean en MySQL con `CREATE ROLE` dentro de `db/init/01_schema_roles_procedures.sql`. No son solamente validaciones de Flask.

| Rol DBMS | Usuario de prueba | Tablas principales | Operaciones permitidas |
| --- | --- | --- | --- |
| `rol_admin` | `admin / secret` | Todas | `SELECT`, `INSERT`, `UPDATE`, `DELETE`, `EXECUTE` |
| `rol_inventario` | `inventario / secret` | `categorias`, `proveedores`, `productos`, `movimientos_stock` | Consulta de catalogos, alta/edicion de proveedores y productos, ajustes de stock, procedimientos de inventario |
| `rol_ventas` | `ventas / secret` | `productos`, `clientes`, `compras`, `detalle_compras`, `empleados` | Consulta de productos, mantenimiento basico de clientes, registro de ventas |
| `rol_reportes` | `reportes / secret` | `categorias`, `productos`, `clientes`, `empleados`, `compras`, `detalle_compras` | Lectura y ejecucion de reportes |
| `rol_auditor` | `auditor / secret` | Todas | Lectura general y reportes, sin escritura |

La aplicacion tambien protege rutas y vistas por el rol guardado en la sesion. Eso evita que un usuario entre a pantallas que no corresponden a su trabajo aunque conozca la URL.
