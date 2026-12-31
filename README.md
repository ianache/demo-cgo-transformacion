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

### Pruebas

Dependencias de desarrollo: `pip install -e ".[dev]"`, después `pytest`.
