CREATE DATABASE IF NOT EXISTS tienda_proyecto3;
USE tienda_proyecto3;

CREATE TABLE categorias (
  id INT AUTO_INCREMENT PRIMARY KEY,
  nombre VARCHAR(80) NOT NULL UNIQUE,
  descripcion VARCHAR(180) NULL,
  activa BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE proveedores (
  id INT AUTO_INCREMENT PRIMARY KEY,
  nombre VARCHAR(120) NOT NULL,
  telefono VARCHAR(30) NULL,
  correo VARCHAR(120) NULL,
  activo BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE productos (
  id INT AUTO_INCREMENT PRIMARY KEY,
  nombre VARCHAR(120) NOT NULL,
  categoria_id INT NOT NULL,
  proveedor_id INT NOT NULL,
  precio DECIMAL(10,2) NOT NULL,
  stock INT NOT NULL DEFAULT 0,
  stock_minimo INT NOT NULL DEFAULT 5,
  activo BOOLEAN NOT NULL DEFAULT TRUE,
  CONSTRAINT fk_producto_categoria FOREIGN KEY (categoria_id) REFERENCES categorias(id),
  CONSTRAINT fk_producto_proveedor FOREIGN KEY (proveedor_id) REFERENCES proveedores(id),
  CONSTRAINT chk_producto_precio CHECK (precio >= 0),
  CONSTRAINT chk_producto_stock CHECK (stock >= 0)
);

CREATE TABLE clientes (
  id INT AUTO_INCREMENT PRIMARY KEY,
  nombre VARCHAR(120) NOT NULL,
  nit VARCHAR(20) NOT NULL UNIQUE,
  telefono VARCHAR(30) NULL
);

CREATE TABLE empleados (
  id INT AUTO_INCREMENT PRIMARY KEY,
  nombre VARCHAR(120) NOT NULL,
  puesto VARCHAR(80) NOT NULL
);

CREATE TABLE usuarios (
  id INT AUTO_INCREMENT PRIMARY KEY,
  usuario VARCHAR(40) NOT NULL UNIQUE,
  password VARCHAR(80) NOT NULL,
  rol VARCHAR(30) NOT NULL,
  empleado_id INT NULL,
  activo BOOLEAN NOT NULL DEFAULT TRUE,
  CONSTRAINT fk_usuario_empleado FOREIGN KEY (empleado_id) REFERENCES empleados(id)
);

CREATE TABLE compras (
  id INT AUTO_INCREMENT PRIMARY KEY,
  cliente_id INT NOT NULL,
  empleado_id INT NOT NULL,
  fecha DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  total DECIMAL(10,2) NOT NULL DEFAULT 0,
  estado VARCHAR(20) NOT NULL DEFAULT 'pagada',
  CONSTRAINT fk_compra_cliente FOREIGN KEY (cliente_id) REFERENCES clientes(id),
  CONSTRAINT fk_compra_empleado FOREIGN KEY (empleado_id) REFERENCES empleados(id)
);

CREATE TABLE detalle_compras (
  id INT AUTO_INCREMENT PRIMARY KEY,
  compra_id INT NOT NULL,
  producto_id INT NOT NULL,
  cantidad INT NOT NULL,
  precio_unitario DECIMAL(10,2) NOT NULL,
  subtotal DECIMAL(10,2) NOT NULL,
  CONSTRAINT fk_detalle_compra FOREIGN KEY (compra_id) REFERENCES compras(id),
  CONSTRAINT fk_detalle_producto FOREIGN KEY (producto_id) REFERENCES productos(id),
  CONSTRAINT chk_detalle_cantidad CHECK (cantidad > 0)
);

CREATE TABLE movimientos_stock (
  id INT AUTO_INCREMENT PRIMARY KEY,
  producto_id INT NOT NULL,
  cantidad INT NOT NULL,
  motivo VARCHAR(160) NOT NULL,
  fecha DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_movimiento_producto FOREIGN KEY (producto_id) REFERENCES productos(id)
);

CREATE ROLE IF NOT EXISTS 'rol_admin', 'rol_inventario', 'rol_ventas', 'rol_reportes', 'rol_auditor';
REVOKE ALL PRIVILEGES, GRANT OPTION FROM 'rol_admin', 'rol_inventario', 'rol_ventas', 'rol_reportes', 'rol_auditor';

GRANT SELECT, INSERT, UPDATE, DELETE, EXECUTE ON tienda_proyecto3.* TO 'rol_admin';

GRANT SELECT ON tienda_proyecto3.categorias TO 'rol_inventario';
GRANT SELECT, INSERT, UPDATE ON tienda_proyecto3.proveedores TO 'rol_inventario';
GRANT SELECT, INSERT, UPDATE ON tienda_proyecto3.productos TO 'rol_inventario';
GRANT SELECT, INSERT ON tienda_proyecto3.movimientos_stock TO 'rol_inventario';

GRANT SELECT ON tienda_proyecto3.productos TO 'rol_ventas';
GRANT SELECT, INSERT, UPDATE ON tienda_proyecto3.clientes TO 'rol_ventas';
GRANT SELECT, INSERT ON tienda_proyecto3.compras TO 'rol_ventas';
GRANT SELECT, INSERT ON tienda_proyecto3.detalle_compras TO 'rol_ventas';
GRANT SELECT ON tienda_proyecto3.empleados TO 'rol_ventas';

GRANT SELECT ON tienda_proyecto3.categorias TO 'rol_reportes';
GRANT SELECT ON tienda_proyecto3.productos TO 'rol_reportes';
GRANT SELECT ON tienda_proyecto3.clientes TO 'rol_reportes';
GRANT SELECT ON tienda_proyecto3.empleados TO 'rol_reportes';
GRANT SELECT ON tienda_proyecto3.compras TO 'rol_reportes';
GRANT SELECT ON tienda_proyecto3.detalle_compras TO 'rol_reportes';

GRANT SELECT ON tienda_proyecto3.* TO 'rol_auditor';

GRANT 'rol_admin', 'rol_inventario', 'rol_ventas', 'rol_reportes', 'rol_auditor' TO 'proy3'@'%';
SET DEFAULT ROLE ALL TO 'proy3'@'%';

DELIMITER //

CREATE PROCEDURE sp_crear_producto(
  IN p_nombre VARCHAR(120),
  IN p_categoria_id INT,
  IN p_proveedor_id INT,
  IN p_precio DECIMAL(10,2),
  IN p_stock INT,
  IN p_stock_minimo INT,
  OUT p_producto_id INT,
  OUT p_mensaje VARCHAR(180)
)
BEGIN
  DECLARE EXIT HANDLER FOR SQLEXCEPTION
  BEGIN
    SET p_producto_id = NULL;
    SET p_mensaje = 'No se pudo crear el producto. Revise categoria, proveedor o valores enviados.';
  END;

  INSERT INTO productos (nombre, categoria_id, proveedor_id, precio, stock, stock_minimo)
  VALUES (p_nombre, p_categoria_id, p_proveedor_id, p_precio, p_stock, p_stock_minimo);

  SET p_producto_id = LAST_INSERT_ID();
  INSERT INTO movimientos_stock (producto_id, cantidad, motivo)
  VALUES (p_producto_id, p_stock, 'Ingreso inicial');
  SET p_mensaje = 'Producto creado correctamente';
END//

CREATE PROCEDURE sp_actualizar_precio(
  IN p_producto_id INT,
  IN p_precio DECIMAL(10,2)
)
BEGIN
  UPDATE productos
  SET precio = p_precio
  WHERE id = p_producto_id AND activo = TRUE;
END//

CREATE PROCEDURE sp_ajustar_stock(
  IN p_producto_id INT,
  IN p_cantidad INT,
  IN p_motivo VARCHAR(160)
)
BEGIN
  UPDATE productos
  SET stock = stock + p_cantidad
  WHERE id = p_producto_id AND activo = TRUE;

  INSERT INTO movimientos_stock (producto_id, cantidad, motivo)
  VALUES (p_producto_id, p_cantidad, p_motivo);
END//

CREATE PROCEDURE sp_registrar_venta(
  IN p_cliente_id INT,
  IN p_empleado_id INT,
  IN p_producto_id INT,
  IN p_cantidad INT,
  OUT p_compra_id INT,
  OUT p_mensaje VARCHAR(180)
)
BEGIN
  DECLARE v_precio DECIMAL(10,2);
  DECLARE v_stock INT;
  DECLARE v_total DECIMAL(10,2);

  DECLARE EXIT HANDLER FOR SQLEXCEPTION
  BEGIN
    ROLLBACK;
    SET p_compra_id = NULL;
    SET p_mensaje = 'Venta cancelada. Se hizo ROLLBACK por error en la transaccion.';
  END;

  START TRANSACTION;

  SELECT precio, stock INTO v_precio, v_stock
  FROM productos
  WHERE id = p_producto_id AND activo = TRUE
  FOR UPDATE;

  IF v_stock IS NULL OR v_stock < p_cantidad THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Stock insuficiente';
  END IF;

  SET v_total = v_precio * p_cantidad;

  INSERT INTO compras (cliente_id, empleado_id, total)
  VALUES (p_cliente_id, p_empleado_id, v_total);
  SET p_compra_id = LAST_INSERT_ID();

  INSERT INTO detalle_compras (compra_id, producto_id, cantidad, precio_unitario, subtotal)
  VALUES (p_compra_id, p_producto_id, p_cantidad, v_precio, v_total);

  UPDATE productos
  SET stock = stock - p_cantidad
  WHERE id = p_producto_id;

  INSERT INTO movimientos_stock (producto_id, cantidad, motivo)
  VALUES (p_producto_id, -p_cantidad, CONCAT('Venta #', p_compra_id));

  COMMIT;
  SET p_mensaje = 'Venta registrada correctamente';
END//

CREATE PROCEDURE sp_reporte_ventas_categoria()
BEGIN
  SELECT c.nombre AS categoria,
         SUM(dc.cantidad) AS unidades,
         SUM(dc.subtotal) AS total_vendido
  FROM detalle_compras dc
  JOIN productos p ON p.id = dc.producto_id
  JOIN categorias c ON c.id = p.categoria_id
  GROUP BY c.id, c.nombre
  ORDER BY total_vendido DESC;
END//

CREATE PROCEDURE sp_productos_bajo_stock()
BEGIN
  SELECT p.id, p.nombre, p.stock, p.stock_minimo, pr.nombre AS proveedor
  FROM productos p
  JOIN proveedores pr ON pr.id = p.proveedor_id
  WHERE p.activo = TRUE AND p.stock <= p.stock_minimo
  ORDER BY p.stock ASC, p.nombre ASC;
END//

DELIMITER ;

GRANT EXECUTE ON PROCEDURE tienda_proyecto3.sp_crear_producto TO 'rol_inventario';
GRANT EXECUTE ON PROCEDURE tienda_proyecto3.sp_ajustar_stock TO 'rol_inventario';
GRANT EXECUTE ON PROCEDURE tienda_proyecto3.sp_actualizar_precio TO 'rol_inventario';
GRANT EXECUTE ON PROCEDURE tienda_proyecto3.sp_registrar_venta TO 'rol_ventas';
GRANT EXECUTE ON PROCEDURE tienda_proyecto3.sp_reporte_ventas_categoria TO 'rol_reportes';
GRANT EXECUTE ON PROCEDURE tienda_proyecto3.sp_productos_bajo_stock TO 'rol_reportes';
GRANT EXECUTE ON PROCEDURE tienda_proyecto3.sp_reporte_ventas_categoria TO 'rol_auditor';
GRANT EXECUTE ON PROCEDURE tienda_proyecto3.sp_productos_bajo_stock TO 'rol_auditor';
