# Demo CGo Transformación

Repositorio aislado para validar el worker MVP4 de Software Factory.
El feature inicial transforma tramas de posición y preserva la marca
de tiempo original del dispositivo.

## Uso de `transform_position`

```python
from cgo_transformacion.position import transform_position

frame = {
    "frame_type": "position",
    "device_id": "DEV-001",
    "latitude": -12.0464,
    "longitude": -77.0428,
    "device_timestamp": "2026-01-02T03:04:05Z",
}

result = transform_position(frame)
```

Entrada (`frame`):

```json
{
  "frame_type": "position",
  "device_id": "DEV-001",
  "latitude": -12.0464,
  "longitude": -77.0428,
  "device_timestamp": "2026-01-02T03:04:05Z"
}
```

Salida (`result`), con las mismas propiedades y `event_timestamp` igual a `device_timestamp`:

```json
{
  "frame_type": "position",
  "device_id": "DEV-001",
  "latitude": -12.0464,
  "longitude": -77.0428,
  "device_timestamp": "2026-01-02T03:04:05Z",
  "event_timestamp": "2026-01-02T03:04:05Z",
  "vehicle_id": "dev-001"
}
```

### Reglas

- `device_timestamp` debe ser RFC 3339 con `Z` o un offset explícito
  (por ejemplo `-05:00`). Si falta, tiene formato inválido o no tiene zona
  horaria, se lanza `ValueError`.
- `frame_type` distinto de `"position"` lanza `ValueError`.
- Nunca se usa la hora de procesamiento. La trama de entrada no se modifica.
- `vehicle_id` siempre está presente en la salida y tiene el mismo valor que
  `device_id`, normalizado: string, sin espacios al inicio o al final, y en
  minúsculas (por ejemplo `" DEV-001 "` → `"dev-001"`).
- Si `device_id` falta, no es string o queda vacío tras recortarlo, `vehicle_id`
  es `None`. No se lanza `ValueError` por este motivo.
- `device_id` se conserva sin cambios en la salida.

## API: obtener las posiciones transformadas

Función pública de Python (sin endpoint HTTP) para registrar tramas y obtener
todas las posiciones transformadas:

```python
from cgo_transformacion import obtener_posiciones_transformadas, registrar_posicion

registrar_posicion(frame)           # transforma la trama y la guarda
posiciones = obtener_posiciones_transformadas()  # lista completa
```

Reglas:

- Las posiciones se guardan en memoria, en el almacén por defecto del proceso
  (`AlmacenPosiciones`). Se pierden al terminar el proceso; no hay persistencia.
- `obtener_posiciones_transformadas()` devuelve **todas** las posiciones, en orden
  de llegada, sin paginación ni filtros. Sin posiciones registradas, devuelve `[]`.
- Cada elemento devuelto es igual a la salida de `transform_position` (incluidos
  `event_timestamp` y `vehicle_id`).
- Una trama inválida (`ValueError` de `transform_position`) no se guarda ni se devuelve.
- Tanto las tramas guardadas como la lista devuelta son copias: modificarlas no
  altera el estado del almacén.

Para usar un almacén propio (por ejemplo, en pruebas), se pasa como argumento
`almacen=AlmacenPosiciones()` a ambas funciones.

## Definición de tramas crudas

`FrameDefinitionRegistry` extrae campos de una trama cruda (cadena) según una
definición registrada con el nombre, la posición y la longitud de cada campo.
No se importa desde el paquete; se usa desde su módulo:

```python
from cgo_transformacion.frame_definition import FrameDefinitionRegistry

registry = FrameDefinitionRegistry()
registry.register(
    "gps_v1",
    [
        {"name": "sequence", "position": 0, "length": 4},
        {"name": "device", "position": 5, "length": 7},
        {"name": "speed", "position": 13, "length": 4},
    ],
)

campos = registry.extract("gps_v1", "0012-DEV-001-12.5")
print(campos)
```

Salida:

```python
{'sequence': '0012', 'device': 'DEV-001', 'speed': '12.5'}
```

Reglas:

- `position` es el índice desde el inicio de la trama, base 0; `length` es el
  número de caracteres del campo. Ambos se miden en caracteres, no en bytes.
- `extract` devuelve un dict con una cadena por campo, sin convertir tipos ni
  recortar espacios (`"0012"` se devuelve como `"0012"`).
- Los caracteres posteriores al último campo se ignoran.
- Se lanza `ValueError` si: la definición está vacía o el nombre ya existe,
  `extract` usa un nombre desconocido, hay campos vacíos o repetidos,
  `position` es negativa, `length` es menor que 1, `position`/`length` no son
  enteros, `raw` no es una cadena o es más corta que algún campo. Un `register`
  fallido no deja la definición registrada.

### Pruebas

Dependencias de desarrollo: `pip install -e ".[dev]"`, después `pytest`.
