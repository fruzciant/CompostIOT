# CompostIOT Backend (Go + SQLite)

Servidor REST liviano de binario único, diseñado para correr tanto en `localhost` (PC del laboratorio o Raspberry Pi sin internet) como en un servidor en la nube.

## Arranque rápido (Localhost con datos de demostración)

```bash
cd backend
go run ./cmd/server -seed-demo
```

El servidor quedará escuchando en `http://localhost:8080`.

### Credenciales de demostración (solo con `-seed-demo`)
- **Instructor / Administrador (`admin`)**: `instructor` / `compost2026`
- **Aprendiz (`aprendiz`)**: `aprendiz` / `aprendiz2026`
- **Clave Gateway Demo**: `ciot_demo_gateway_2026`

Están publicadas aquí: no uses `-seed-demo` en un servidor accesible desde internet.

### Primer arranque sin `-seed-demo`
Solo se crea el administrador `instructor`, con la contraseña de `COMPOST_ADMIN_PASSWORD`. Si no la defines, se genera una y se muestra **una sola vez** en el registro (línea `[SEGURIDAD]`). Los demás usuarios se crean en *Ajustes*.

Si la base de datos aún tenía las contraseñas de demostración, se reemplazan de la misma forma.

El login se bloquea 15 minutos tras 10 intentos fallidos desde un mismo origen (100 por usuario en total).

## Simulador de lecturas LoRa (sin hardware físico todavía)

En otra terminal:

```bash
cd backend
go run ./cmd/simulator -url http://localhost:8080 -node NODO-01 -interval 3s -count 10
```

## Compilar binario único portable

```bash
cd backend
go build -o bin/compostiot-server ./cmd/server
./bin/compostiot-server -port 8080 -db ./compostiot.db -seed-demo
```

## Variables de entorno (opcionales para nube)

| Variable | Defecto | Descripción |
| :--- | :--- | :--- |
| `COMPOST_PORT` | `8080` | Puerto HTTP |
| `COMPOST_DB_PATH` | `./compostiot.db` | Ruta de la base de datos SQLite |
| `COMPOST_JWT_SECRET` | *(generada)* | Clave HS256 de las sesiones, mínimo 32 caracteres. Vacía: se genera y se guarda en `<bd>.jwt-key` |
| `COMPOST_ADMIN_PASSWORD` | *(generada)* | Contraseña inicial de `instructor`, mínimo 8 caracteres |
| `COMPOST_SERVER_NAME` | `CompostIOT Localhost` | Nombre visible en `/api/v1/health` |
| `COMPOST_SEED_DEMO` | `false` | Cargar pilas y curvas de ejemplo si la BD está vacía |

## Ejecutar pruebas

```bash
cd backend
go test -v ./...
```
