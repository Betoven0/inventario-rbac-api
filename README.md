# Inventario con roles y bitácora

Sistema de inventario para un almacén. Cada rol ve y hace solo lo que le corresponde, y cada
movimiento de stock queda registrado con quién lo hizo, cuándo y por qué.

**FastAPI, SQLAlchemy asíncrono, React y JWT.**

![Pantalla de inventario con un rack que muestra las existencias de cada producto](docs/inventario.png)

## Qué se puede hacer

Al ejecutarlo en tu equipo, el modo demo incluye un selector de rol para entrar con un clic, sin
registrarse.

| Acción | Admin | Operador | Visor |
|---|:-:|:-:|:-:|
| Ver, buscar y filtrar el inventario | ✅ | ✅ | ✅ |
| Registrar entradas y salidas | ✅ | ✅ | |
| Consultar la bitácora y el historial de un producto | ✅ | ✅ | |
| Ajustar existencias por conteo físico | ✅ | | |
| Crear y editar productos | ✅ | | |
| Descargar reportes CSV | ✅ | | |
| Cambiar roles y desactivar cuentas | ✅ | | |

![Historial de movimientos de un producto](docs/historial.png)

## Cómo está hecho

```
React (Vite)  ──JWT──▶  FastAPI  ──▶  permisos  ──▶  servicio  ──▶  SQLite
                                                                  stock + bitácora
                                                                  en una transacción
```

### Decisiones técnicas

- **Los permisos los decide la API.** El frontend oculta botones según lo que devuelve `/auth/me`,
  pero cada endpoint vuelve a comprobar el permiso. Mostrar un botón oculto no da acceso.
- **El rol se lee de la base en cada petición, no del token.** Si se desactiva una cuenta, su
  token deja de servir al instante.
- **Dos salidas simultáneas no dejan el stock en negativo.** La resta se hace con un
  `UPDATE ... WHERE stock >= cantidad`: la base valida y descuenta en una sola instrucción.
- **El stock y su registro se guardan juntos o no se guarda ninguno.**
- **Siempre queda al menos un Admin activo**, y nadie puede modificar su propia cuenta.
- **Los reportes CSV se envían por partes**, sin cargar todo el archivo en memoria. Las celdas que
  empiezan con `=`, `+`, `-` o `@` se neutralizan para que Excel no las ejecute como fórmulas.
- **Las fechas se guardan en UTC y se filtran en la zona horaria del usuario.** Así, "hoy" es
  realmente su día.

## Ejecutarlo en tu equipo

Probado con Python 3.14 y Node.js 26.

**API**

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env    # cambia SECRET_KEY y FIRST_ADMIN_PASSWORD
uvicorn app.main:app --reload
```

La documentación interactiva queda en http://localhost:8000/docs.

**Frontend**, en otra terminal:

```bash
cd frontend
npm install
npm run dev
```

Abre http://localhost:5173. Con `DEMO_MODE=true` se crean productos y usuarios de ejemplo.

## Pruebas

```bash
pytest                      # API
cd frontend && npm test     # frontend
```

Cubren permisos por rol, stock insuficiente, cuentas desactivadas, inyección en CSV, zonas
horarias y qué ve cada rol en pantalla.

## Estructura

```
app/
├── api/v1/      endpoints y comprobación de permisos
├── core/        configuración, seguridad y matriz de permisos
├── models/      tablas
├── schemas/     validación de entrada y salida
├── services/    reglas de inventario
└── db/          conexión y datos de ejemplo
frontend/src/
├── api.js       única puerta hacia la API
├── views/       inventario, bitácora, usuarios y acceso
└── components/  piezas de la interfaz
tests/           pruebas de la API
```

## Límites actuales

- Usa SQLite, suficiente para la demo. Con varios servidores habría que pasar a PostgreSQL.
- Las tablas se crean al arrancar. Para cambiar el esquema sin perder datos haría falta agregar
  migraciones con Alembic.
- En modo demo cualquiera puede entrar como Admin, así que no se deben registrar datos reales.
