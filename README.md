# POS Restaurant Waitlist for Odoo

Este repositorio agrega una personalizacion simple y funcional para el modulo de Restaurante de Odoo: una lista de espera para registrar clientes, tamano del grupo, tiempo estimado de espera, estado del turno y mesa asignada cuando la mesa queda disponible.

## Cambio realizado

Se creo el addon `pos_restaurant_waitlist`, que extiende la solucion de `pos_restaurant` con:

- un nuevo modelo `restaurant.waitlist`
- estados de atencion: `Waiting`, `Called`, `Seated`, `Cancelled` y `No Show`
- acciones rapidas para llamar al cliente, sentarlo, reabrir el turno o cerrar el registro
- vistas de lista, busqueda y formulario
- acceso directo desde la pantalla de mesas del POS mediante el boton `Lista de espera`
- relacion opcional con pisos (`restaurant.floor`) y mesas (`restaurant.table`)

La implementacion es pequena, pero suficiente para demostrar una mejora real al flujo operativo de un restaurante dentro de Odoo.

## Estructura del proyecto

```text
.
|-- addons/
|   `-- pos_restaurant_waitlist/
|-- config/
|   `-- odoo.conf
|-- docker-compose.yml
|-- compose.yaml
`-- README.md
```

## Requisitos

- Docker
- Docker Compose

## Instalacion y ejecucion

1. Levantar los contenedores:

   ```bash
   docker compose up -d
   ```

2. Abrir Odoo en `http://localhost:8069`.

3. Crear una base de datos nueva.

   Datos utiles incluidos en este repositorio:

   - Master Password: `admin`
   - PostgreSQL user: `odoo`
   - PostgreSQL password: `odoo`

4. Instalar los modulos base:

   - `Point of Sale`
   - `Restaurant`

5. Activar el modo desarrollador y actualizar la lista de aplicaciones.

6. Buscar e instalar el modulo `POS Restaurant Waitlist`.

## Uso basico

1. Ir a `Point of Sale > Lista de espera`.
2. Crear un nuevo registro para un cliente en espera.
3. Registrar nombre, telefono, tamano del grupo, tiempo estimado y piso preferido.
4. Cuando haya una mesa disponible, asignarla y usar `Seat Party`.
5. Si el cliente no llega o cancela, usar `No Show` o `Cancel`.

Tambien puedes operar la lista directamente desde la pantalla de mesas del POS con el boton `Lista de espera`.

## Archivos principales

- `docker-compose.yml`: levanta Odoo y PostgreSQL.
- `config/odoo.conf`: configura conexion, puerto y ruta de addons.
- `addons/pos_restaurant_waitlist`: contiene la personalizacion solicitada.

## Nota

El archivo `compose.yaml` se mantuvo en el repositorio, pero `docker-compose.yml` ya incluye la configuracion necesaria para la entrega y para levantar el proyecto con el addon custom montado.
