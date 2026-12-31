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
  "event_timestamp": "2026-01-02T03:04:05Z"
}
```

### Reglas

- `device_timestamp` debe ser RFC 3339 con `Z` o un offset explícito
  (por ejemplo `-05:00`). Si falta, tiene formato inválido o no tiene zona
  horaria, se lanza `ValueError`.
- `frame_type` distinto de `"position"` lanza `ValueError`.
- Nunca se usa la hora de procesamiento. La trama de entrada no se modifica.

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
- Cada elemento devuelto es igual a la salida de `transform_position` (incluido
  `event_timestamp`).
- Una trama inválida (`ValueError` de `transform_position`) no se guarda ni se devuelve.
- Tanto las tramas guardadas como la lista devuelta son copias: modificarlas no
  altera el estado del almacén.
- `transform_position` no cambia.

Para usar un almacén propio (por ejemplo, en pruebas), se pasa como argumento
`almacen=AlmacenPosiciones()` a ambas funciones.

### Pruebas

Dependencias de desarrollo: `pip install -e ".[dev]"`, después `pytest`.
