USE tienda_proyecto3;

INSERT INTO categorias (nombre, descripcion) VALUES
('Abarrotes', 'Productos basicos de tienda'),
('Bebidas', 'Jugos, gaseosas y agua pura'),
('Limpieza', 'Articulos para limpieza del hogar');

INSERT INTO proveedores (nombre, telefono, correo) VALUES
('Distribuidora El Centro', '2450-1100', 'ventas@elcentro.test'),
('La Bodega Chapina', '2333-4040', 'pedidos@bodegachapina.test'),
('Suministros del Valle', '2201-9090', 'contacto@svalle.test');

INSERT INTO empleados (nombre, puesto) VALUES
('Andrea Morales', 'Administradora'),
('Luis Perez', 'Encargado de inventario'),
('Sofia Garcia', 'Cajera'),
('Mario Lopez', 'Analista de reportes'),
('Claudia Ruiz', 'Auditora');

INSERT INTO usuarios (usuario, password, rol, empleado_id) VALUES
('admin', 'secret', 'admin', 1),
('inventario', 'secret', 'inventario', 2),
('ventas', 'secret', 'ventas', 3),
('reportes', 'secret', 'reportes', 4),
('auditor', 'secret', 'auditor', 5);

INSERT INTO clientes (nombre, nit, telefono) VALUES
('Consumidor Final', 'CF', ''),
('Carlos Mendez', '7823112-5', '5551-1212'),
('Paola Estrada', '9822331-4', '5552-3434');

INSERT INTO productos (nombre, categoria_id, proveedor_id, precio, stock, stock_minimo) VALUES
('Arroz blanco 1 lb', 1, 1, 7.50, 35, 8),
('Frijol negro 1 lb', 1, 1, 8.25, 24, 8),
('Agua pura 600 ml', 2, 2, 4.00, 48, 12),
('Jugo de naranja', 2, 2, 6.75, 18, 10),
('Cloro 1 litro', 3, 3, 11.00, 9, 10);

INSERT INTO movimientos_stock (producto_id, cantidad, motivo) VALUES
(1, 35, 'Carga inicial'),
(2, 24, 'Carga inicial'),
(3, 48, 'Carga inicial'),
(4, 18, 'Carga inicial'),
(5, 9, 'Carga inicial');
