# Sabor Andino – Sistema de acopio

Sistema web para **Sabor Andino S.R.L.** (organización simulada): registra a los productores de los Valles Calchaquíes, los productos con su lote, el precio de referencia de cada campaña, los comprobantes de acopio, los anticipos y la cuenta de cada productor.

Grupo 3 · Práctica Profesional II · Instituto Superior del Milagro Nº 8207 · 2026.

## Integrantes y roles

| Integrante | Rol Scrum | Qué hizo |
|---|---|---|
| María Catanese | Product Owner | Análisis, backlog, validación de cada historia y documentación |
| Brian Yurquina | Scrum Master (Sprint 1) · Development Team | Pantallas, formularios y navegación |
| Fernando López | Scrum Master (Sprint 2) · Development Team | Modelo de datos, reglas de negocio, permisos y pruebas |
| Nahir Chávez | Development Team | Pruebas funcionales |

## Módulos del sistema

Aplicación web desarrollada con **Django, PostgreSQL y Docker**.

| Módulo | Qué resuelve | Historias |
|---|---|---|
| `cuentas` | Registro con aprobación y rol, ingreso seguro con bloqueo por intentos, gestión de usuarios, perfil y matriz de permisos por rol | HU01–HU04 |
| `productores` | Padrón de productores (DNI/CUIT único, activar o desactivar sin borrar) y productos con lote vinculados a cada productor | HU05–HU08, HU17 |
| `precios` | Campaña vigente y precio de referencia por kilo de cada producto (solo Gerencia) | HU09 |
| `acopio` | Comprobantes con número único y cálculos automáticos, carga diferida, anticipos con aviso de duplicado y anulaciones con autorización de Gerencia | HU10–HU13 |
| `acopio` (cuentas) | Cuenta de cada productor, comprobantes por período, anulaciones del período y saldos pendientes | HU14–HU16 |
| `inicio` | Resumen de la campaña según el rol y datos de ejemplo (`cargar_demo`) | Todas |

## Instalar y ejecutar

Requisitos: **Docker Desktop** (Windows) o Docker Engine (Ubuntu). No hace falta instalar Python ni PostgreSQL. La carpeta del proyecto tiene que estar **fuera de OneDrive**.

Las guías completas de instalación están en `docs/01_WINDOWS.txt` y `docs/02_UBUNTU.txt`. Resumen en Windows (PowerShell, dentro de la carpeta del proyecto):

1. Generar la configuración local (crea `.env` con claves propias; **nunca se sube a GitHub**):
   ```
   docker run --rm --mount "type=bind,source=$($PWD.Path),target=/workspace" -w /workspace python:3.12-slim-bookworm@sha256:6a0e06f5ba0b373d051aabd3fffb9b873f27f9a2a3a14bcbe37dee6f0e3bbc70 python scripts/configurar.py
   ```
2. Construir e iniciar:
   ```
   docker compose up --build -d
   ```
3. Crear el administrador del sistema:
   ```
   docker compose exec web python manage.py createsuperuser
   ```
4. Cargar los datos de ejemplo de Sabor Andino (al menos 10 registros en cada tabla: 10 campañas, 10 productos con lote y precio, 12 productores, 24 comprobantes, 12 anticipos y 10 usuarios, uno o más por rol). Reemplazar `UNA_CLAVE` por una contraseña de 10 caracteres o más; es la clave de los usuarios de ejemplo (`gerencia.demo`, `admin.demo`, `compras.demo`, `acopio.demo`, etc.):
   ```
   docker compose exec web python manage.py cargar_demo --usuario admin --clave UNA_CLAVE
   ```
5. Abrir **http://localhost:8000**.

Para el primer uso: cada persona se registra en «Solicitá acceso» y el administrador (o un usuario con rol Administración) aprueba la cuenta y le asigna el rol en **Usuarios**.

Detener y volver otro día: `docker compose stop` y `docker compose start`. No usar `docker compose down -v`: borra la base de datos.

## Cómo ejecutar las pruebas

```
docker compose exec web python manage.py test --noinput
docker compose exec web python manage.py check
docker compose exec web python manage.py makemigrations --check --dry-run
```

Son 50 pruebas, agrupadas por aplicación: cuentas (22), productores (8), precios (4) y acopio (16). Cubren todas las historias de usuario.

## Qué puede hacer cada rol

| Función | Gerencia | Administración | Compras | Acopiador |
|---|---|---|---|---|
| Aprobar cuentas, asignar rol, desactivar | — | Sí | — | — |
| Cargar y editar productores, vincular productos | Ver | Ver | Sí | Ver |
| Cargar productos con lote | Sí | Ver | Sí | Ver |
| Fijar campaña vigente y precios | Sí | Ver | Ver | Ver |
| Registrar comprobantes (en el momento o carga diferida) | Ver | Ver | Sí | Sí |
| Pedir la anulación de comprobantes y anticipos (con motivo) | — | — | Sí | — |
| Autorizar anulaciones (con su usuario y clave) | Sí | — | — | — |
| Registrar anticipos | Ver | Ver | Sí | Sí |
| Cuenta del productor, listados y saldos | Sí | Sí | Sí | — |

Los permisos se controlan en el servidor, en cada vista (`cuentas/permisos.py`).

## Carga diferida (sin señal en Cachi)

El sistema es web y necesita conexión. Cuando en Cachi no hay señal, el acopiador hace el comprobante en papel, como hoy, y después lo carga marcando **carga diferida**, con el número del papel y la fecha y hora real de la entrega. El sistema no acepta dos veces el mismo número de papel en una campaña y calcula la fecha de pago desde la fecha real de la entrega.

## Las operaciones con plata no se eliminan

Los comprobantes y los anticipos no se pueden eliminar: ni desde las pantallas, ni desde el panel de administración, ni desde el código (`delete()` da error). Se **anulan**:

- Compras pide la anulación y escribe el motivo (obligatorio).
- Gerencia la autoriza con su usuario y clave, en la misma pantalla. Nadie se autoriza a sí mismo.
- Se guardan quién la pidió, quién la autorizó, la fecha y hora y el motivo.
- Lo anulado deja de contar en la cuenta del productor, pero aparece aparte en **Cuentas → Comprobantes por período**, en «Anulaciones del período».

Los productores y productos (datos maestros) se desactivan, no se borran.

## Estructura

```
config/        configuración y rutas principales
cuentas/       registro, aprobación con rol, acceso, usuarios y perfil
productores/   productores, productos con lote y su relación 
precios/       campañas y precios de referencia 
acopio/        comprobantes, carga diferida, anticipos, cuentas y listados 
inicio/        inicio, salud y datos de ejemplo
templates/     pantallas
static/css/    estilos (colores de Sabor Andino)
docs/          guías de instalación
docs-proyecto/ DER y DFD (draw.io), planilla Scrum, planilla de pruebas y manuales de uso por rol
```

Cada módulo sigue el recorrido ruta → vista → formulario → modelo → PostgreSQL. Las reglas de negocio que cambian datos (numerar y registrar comprobantes, anular, aprobar cuentas) están en `services.py`, dentro de transacciones.
