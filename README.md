# Coach de Hábitos con IA (MVP)

Aplicación web mínima para registrar 1-3 hábitos, hacer check-in diario y recibir mensajes de acompañamiento según estado y tono del coach.

## Ejecutar en Windows (recomendado)

```bat
python -m venv virtual
virtual\Scripts\activate
python appbienestar.py
```

Luego abre `http://localhost:8000`.

## Ejecutar en Linux/Mac

```bash
python3 app.py
```

## Funcionalidades

- Crear hábitos con meta y unidad.
- Registrar estado diario: hecho, parcial o no pude.
- Configurar tono del coach (amable, directo, motivador).
- Endpoint JSON de mensaje personalizado: `/message/<habit_id>`.

## Persistencia

Los datos se guardan localmente en `data.json`.

## Solución de error común en Windows

Si ves `SyntaxError: invalid character '–' (U+2013)`:

- Asegúrate de ejecutar **este repositorio** (`app.py` o `appbienestar.py`) y no otro archivo copiado con texto suelto.
- Evita texto descriptivo fuera de comentarios o comillas triples en archivos `.py`.
- Si escribes rangos, usa guion normal `-` en lugar de `–`.
