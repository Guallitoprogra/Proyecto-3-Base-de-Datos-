# Proyecto 3 - Base de Datos

Aplicacion web para manejar inventario y ventas de una tienda.

## Levantar el proyecto

1. Crear el archivo `.env` a partir de `.env.example`.
2. Ejecutar:

```bash
docker compose up --build
```

3. Abrir la aplicacion en `http://localhost:5000`.

Credenciales de la base de datos para calificacion:

```text
usuario: proy3
contrasena: secret
base: tienda_proyecto3
```

La aplicacion usa Flask, MySQL y SQLAlchemy como ORM.
