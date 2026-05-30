import os
from functools import wraps

from flask import Flask, flash, redirect, render_template, request, session, url_for
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text


db = SQLAlchemy()


class Categoria(db.Model):
    __tablename__ = "categorias"
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(80), nullable=False, unique=True)
    descripcion = db.Column(db.String(180))
    activa = db.Column(db.Boolean, nullable=False, default=True)


class Proveedor(db.Model):
    __tablename__ = "proveedores"
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)
    telefono = db.Column(db.String(30))
    correo = db.Column(db.String(120))
    activo = db.Column(db.Boolean, nullable=False, default=True)


class Producto(db.Model):
    __tablename__ = "productos"
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)
    categoria_id = db.Column(db.Integer, db.ForeignKey("categorias.id"), nullable=False)
    proveedor_id = db.Column(db.Integer, db.ForeignKey("proveedores.id"), nullable=False)
    precio = db.Column(db.Numeric(10, 2), nullable=False)
    stock = db.Column(db.Integer, nullable=False, default=0)
    stock_minimo = db.Column(db.Integer, nullable=False, default=5)
    activo = db.Column(db.Boolean, nullable=False, default=True)
    categoria = db.relationship("Categoria")
    proveedor = db.relationship("Proveedor")


class Cliente(db.Model):
    __tablename__ = "clientes"
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)
    nit = db.Column(db.String(20), nullable=False, unique=True)
    telefono = db.Column(db.String(30))


class Empleado(db.Model):
    __tablename__ = "empleados"
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)
    puesto = db.Column(db.String(80), nullable=False)


class Usuario(db.Model):
    __tablename__ = "usuarios"
    id = db.Column(db.Integer, primary_key=True)
    usuario = db.Column(db.String(40), nullable=False, unique=True)
    password = db.Column(db.String(80), nullable=False)
    rol = db.Column(db.String(30), nullable=False)
    empleado_id = db.Column(db.Integer, db.ForeignKey("empleados.id"))
    activo = db.Column(db.Boolean, nullable=False, default=True)
    empleado = db.relationship("Empleado")


class Compra(db.Model):
    __tablename__ = "compras"
    id = db.Column(db.Integer, primary_key=True)
    cliente_id = db.Column(db.Integer, db.ForeignKey("clientes.id"), nullable=False)
    empleado_id = db.Column(db.Integer, db.ForeignKey("empleados.id"), nullable=False)
    fecha = db.Column(db.DateTime)
    total = db.Column(db.Numeric(10, 2), nullable=False)
    estado = db.Column(db.String(20), nullable=False)
    cliente = db.relationship("Cliente")
    empleado = db.relationship("Empleado")


ROLE_NAMES = {
    "admin": "Administrador",
    "inventario": "Inventario",
    "ventas": "Ventas",
    "reportes": "Reportes",
    "auditor": "Auditor",
}


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.getenv("FLASK_SECRET_KEY", "dev-secret")
    app.config["SQLALCHEMY_DATABASE_URI"] = (
        f"mysql+pymysql://{os.getenv('DB_USER', 'proy3')}:"
        f"{os.getenv('DB_PASSWORD', 'secret')}@{os.getenv('DB_HOST', 'localhost')}:3306/"
        f"{os.getenv('DB_NAME', 'tienda_proyecto3')}"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    db.init_app(app)
    register_routes(app)
    return app


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "usuario" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped


def roles_required(*roles):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if "usuario" not in session:
                return redirect(url_for("login"))
            if session.get("rol") not in roles:
                flash("No tienes permiso para entrar a esa pantalla.", "warning")
                return redirect(url_for("dashboard"))
            return view(*args, **kwargs)

        return wrapped

    return decorator


def call_out_procedure(sql, output_names, params=None):
    db.session.execute(text(sql), params or {})
    row = db.session.execute(text("SELECT " + ", ".join(output_names))).mappings().first()
    db.session.commit()
    return row


def fetch_procedure_rows(sql):
    rows = db.session.execute(text(sql)).mappings().all()
    db.session.commit()
    return rows


def register_routes(app):
    @app.context_processor
    def inject_user():
        return {"current_user": session, "role_names": ROLE_NAMES}

    @app.route("/", methods=["GET"])
    def index():
        if "usuario" in session:
            return redirect(url_for("dashboard"))
        return redirect(url_for("login"))

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            usuario = Usuario.query.filter_by(
                usuario=request.form["usuario"].strip(), activo=True
            ).first()
            if usuario and usuario.password == request.form["password"]:
                session.clear()
                session["usuario"] = usuario.usuario
                session["rol"] = usuario.rol
                session["empleado_id"] = usuario.empleado_id
                flash(f"Bienvenido, {usuario.usuario}.", "success")
                return redirect(url_for("dashboard"))
            flash("Usuario o contrasena incorrectos.", "danger")
        return render_template("login.html")

    @app.route("/logout")
    def logout():
        session.clear()
        flash("Sesion cerrada.", "info")
        return redirect(url_for("login"))

    @app.route("/dashboard")
    @login_required
    def dashboard():
        productos = Producto.query.filter_by(activo=True).count()
        clientes = Cliente.query.count()
        ventas = Compra.query.count()
        bajo_stock = Producto.query.filter(
            Producto.activo.is_(True), Producto.stock <= Producto.stock_minimo
        ).count()
        return render_template(
            "dashboard.html",
            productos=productos,
            clientes=clientes,
            ventas=ventas,
            bajo_stock=bajo_stock,
        )

    @app.route("/productos")
    @roles_required("admin", "inventario", "ventas", "reportes", "auditor")
    def productos():
        items = Producto.query.filter_by(activo=True).order_by(Producto.nombre).all()
        categorias = Categoria.query.filter_by(activa=True).order_by(Categoria.nombre).all()
        proveedores = Proveedor.query.filter_by(activo=True).order_by(Proveedor.nombre).all()
        return render_template(
            "productos.html", productos=items, categorias=categorias, proveedores=proveedores
        )

    @app.route("/productos/crear", methods=["POST"])
    @roles_required("admin", "inventario")
    def crear_producto():
        db.session.execute(text("SET @nuevo_id = NULL, @mensaje = NULL"))
        params = {
            "nombre": request.form["nombre"].strip(),
            "categoria_id": request.form["categoria_id"],
            "proveedor_id": request.form["proveedor_id"],
            "precio": request.form["precio"],
            "stock": request.form["stock"],
            "stock_minimo": request.form["stock_minimo"],
        }
        result = call_out_procedure(
            """
            CALL sp_crear_producto(
              :nombre, :categoria_id, :proveedor_id, :precio, :stock, :stock_minimo,
              @nuevo_id, @mensaje
            )
            """,
            ["@nuevo_id AS nuevo_id", "@mensaje AS mensaje"],
            params,
        )
        category = "success" if result and result["nuevo_id"] else "warning"
        flash(result["mensaje"] if result else "Producto procesado.", category)
        return redirect(url_for("productos"))

    @app.route("/productos/<int:producto_id>/precio", methods=["POST"])
    @roles_required("admin", "inventario")
    def actualizar_precio(producto_id):
        db.session.execute(
            text("CALL sp_actualizar_precio(:producto_id, :precio)"),
            {"producto_id": producto_id, "precio": request.form["precio"]},
        )
        db.session.commit()
        flash("Precio actualizado desde stored procedure.", "success")
        return redirect(url_for("productos"))

    @app.route("/productos/<int:producto_id>/stock", methods=["POST"])
    @roles_required("admin", "inventario")
    def ajustar_stock(producto_id):
        db.session.execute(
            text("CALL sp_ajustar_stock(:producto_id, :cantidad, :motivo)"),
            {
                "producto_id": producto_id,
                "cantidad": request.form["cantidad"],
                "motivo": request.form["motivo"].strip() or "Ajuste manual",
            },
        )
        db.session.commit()
        flash("Stock ajustado desde stored procedure.", "success")
        return redirect(url_for("productos"))

    @app.route("/clientes", methods=["GET", "POST"])
    @roles_required("admin", "ventas")
    def clientes():
        if request.method == "POST":
            cliente = Cliente(
                nombre=request.form["nombre"].strip(),
                nit=request.form["nit"].strip(),
                telefono=request.form["telefono"].strip(),
            )
            db.session.add(cliente)
            db.session.commit()
            flash("Cliente creado con ORM.", "success")
            return redirect(url_for("clientes"))
        return render_template("clientes.html", clientes=Cliente.query.order_by(Cliente.nombre).all())

    @app.route("/clientes/<int:cliente_id>", methods=["POST"])
    @roles_required("admin", "ventas")
    def actualizar_cliente(cliente_id):
        cliente = Cliente.query.get_or_404(cliente_id)
        cliente.nombre = request.form["nombre"].strip()
        cliente.telefono = request.form["telefono"].strip()
        db.session.commit()
        flash("Cliente actualizado con ORM.", "success")
        return redirect(url_for("clientes"))

    @app.route("/proveedores", methods=["GET", "POST"])
    @roles_required("admin", "inventario")
    def proveedores():
        if request.method == "POST":
            proveedor = Proveedor(
                nombre=request.form["nombre"].strip(),
                telefono=request.form["telefono"].strip(),
                correo=request.form["correo"].strip(),
            )
            db.session.add(proveedor)
            db.session.commit()
            flash("Proveedor creado con ORM.", "success")
            return redirect(url_for("proveedores"))
        return render_template(
            "proveedores.html", proveedores=Proveedor.query.order_by(Proveedor.nombre).all()
        )

    @app.route("/ventas", methods=["GET", "POST"])
    @roles_required("admin", "ventas")
    def ventas():
        if request.method == "POST":
            db.session.execute(text("SET @compra_id = NULL, @mensaje = NULL"))
            result = call_out_procedure(
                """
                CALL sp_registrar_venta(
                  :cliente_id, :empleado_id, :producto_id, :cantidad, @compra_id, @mensaje
                )
                """,
                ["@compra_id AS compra_id", "@mensaje AS mensaje"],
                {
                    "cliente_id": request.form["cliente_id"],
                    "empleado_id": request.form["empleado_id"],
                    "producto_id": request.form["producto_id"],
                    "cantidad": request.form["cantidad"],
                },
            )
            category = "success" if result and result["compra_id"] else "warning"
            flash(result["mensaje"] if result else "Venta procesada.", category)
            return redirect(url_for("ventas"))
        ventas_recientes = Compra.query.order_by(Compra.id.desc()).limit(10).all()
        return render_template(
            "ventas.html",
            clientes=Cliente.query.order_by(Cliente.nombre).all(),
            productos=Producto.query.filter_by(activo=True).order_by(Producto.nombre).all(),
            empleado_id=session.get("empleado_id") or 1,
            ventas=ventas_recientes,
        )

    @app.route("/reportes")
    @roles_required("admin", "reportes", "auditor")
    def reportes():
        ventas_categoria = fetch_procedure_rows("CALL sp_reporte_ventas_categoria()")
        bajo_stock = fetch_procedure_rows("CALL sp_productos_bajo_stock()")
        return render_template(
            "reportes.html", ventas_categoria=ventas_categoria, bajo_stock=bajo_stock
        )


app = create_app()
