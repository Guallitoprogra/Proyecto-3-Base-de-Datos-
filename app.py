import os
from functools import wraps

from flask import Flask, flash, redirect, render_template, request, session, url_for
from flask_sqlalchemy import SQLAlchemy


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


class DetalleCompra(db.Model):
    __tablename__ = "detalle_compras"
    id = db.Column(db.Integer, primary_key=True)
    compra_id = db.Column(db.Integer, db.ForeignKey("compras.id"), nullable=False)
    producto_id = db.Column(db.Integer, db.ForeignKey("productos.id"), nullable=False)
    cantidad = db.Column(db.Integer, nullable=False)
    precio_unitario = db.Column(db.Numeric(10, 2), nullable=False)
    subtotal = db.Column(db.Numeric(10, 2), nullable=False)


class MovimientoStock(db.Model):
    __tablename__ = "movimientos_stock"
    id = db.Column(db.Integer, primary_key=True)
    producto_id = db.Column(db.Integer, db.ForeignKey("productos.id"), nullable=False)
    cantidad = db.Column(db.Integer, nullable=False)
    motivo = db.Column(db.String(160), nullable=False)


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


def register_routes(app):
    @app.context_processor
    def inject_user():
        return {"current_user": session, "role_names": ROLE_NAMES}

    @app.route("/")
    def index():
        return redirect(url_for("dashboard" if "usuario" in session else "login"))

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
    @login_required
    def productos():
        items = Producto.query.filter_by(activo=True).order_by(Producto.nombre).all()
        categorias = Categoria.query.filter_by(activa=True).order_by(Categoria.nombre).all()
        proveedores = Proveedor.query.filter_by(activo=True).order_by(Proveedor.nombre).all()
        return render_template(
            "productos.html", productos=items, categorias=categorias, proveedores=proveedores
        )

    @app.route("/productos/crear", methods=["POST"])
    @login_required
    def crear_producto():
        producto = Producto(
            nombre=request.form["nombre"].strip(),
            categoria_id=request.form["categoria_id"],
            proveedor_id=request.form["proveedor_id"],
            precio=request.form["precio"],
            stock=request.form["stock"],
            stock_minimo=request.form["stock_minimo"],
        )
        db.session.add(producto)
        db.session.commit()
        flash("Producto creado con ORM.", "success")
        return redirect(url_for("productos"))

    @app.route("/productos/<int:producto_id>/precio", methods=["POST"])
    @login_required
    def actualizar_precio(producto_id):
        producto = Producto.query.get_or_404(producto_id)
        producto.precio = request.form["precio"]
        db.session.commit()
        flash("Precio actualizado con ORM.", "success")
        return redirect(url_for("productos"))

    @app.route("/productos/<int:producto_id>/stock", methods=["POST"])
    @login_required
    def ajustar_stock(producto_id):
        producto = Producto.query.get_or_404(producto_id)
        cantidad = int(request.form["cantidad"])
        producto.stock += cantidad
        db.session.add(
            MovimientoStock(
                producto_id=producto.id,
                cantidad=cantidad,
                motivo=request.form["motivo"].strip() or "Ajuste manual",
            )
        )
        db.session.commit()
        flash("Stock ajustado con ORM.", "success")
        return redirect(url_for("productos"))

    @app.route("/clientes", methods=["GET", "POST"])
    @login_required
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
    @login_required
    def actualizar_cliente(cliente_id):
        cliente = Cliente.query.get_or_404(cliente_id)
        cliente.nombre = request.form["nombre"].strip()
        cliente.telefono = request.form["telefono"].strip()
        db.session.commit()
        flash("Cliente actualizado con ORM.", "success")
        return redirect(url_for("clientes"))

    @app.route("/proveedores", methods=["GET", "POST"])
    @login_required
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
    @login_required
    def ventas():
        if request.method == "POST":
            producto = Producto.query.get_or_404(request.form["producto_id"])
            cantidad = int(request.form["cantidad"])
            if producto.stock < cantidad:
                flash("Stock insuficiente.", "warning")
                return redirect(url_for("ventas"))
            total = producto.precio * cantidad
            compra = Compra(
                cliente_id=request.form["cliente_id"],
                empleado_id=request.form["empleado_id"],
                total=total,
                estado="pagada",
            )
            db.session.add(compra)
            db.session.flush()
            db.session.add(
                DetalleCompra(
                    compra_id=compra.id,
                    producto_id=producto.id,
                    cantidad=cantidad,
                    precio_unitario=producto.precio,
                    subtotal=total,
                )
            )
            producto.stock -= cantidad
            db.session.commit()
            flash("Venta registrada con ORM.", "success")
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
    @login_required
    def reportes():
        ventas_categoria = []
        bajo_stock = Producto.query.filter(
            Producto.activo.is_(True), Producto.stock <= Producto.stock_minimo
        ).all()
        return render_template(
            "reportes.html", ventas_categoria=ventas_categoria, bajo_stock=bajo_stock
        )


app = create_app()
