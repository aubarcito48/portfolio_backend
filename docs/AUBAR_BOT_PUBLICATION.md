# Aubar Bot · ESP32 en el portfolio

## Actualización de imagen · 14 de noviembre de 2026

Se reemplazó el avatar anterior por la fotografía del retrato nuevo en la placa:
`docs/images/aubar-retrato-esp32.jpg`, revisión de Botbar
`754c79173adb40f19819af0f213377c28940ee57`. La URL pública devolvió HTTP 200
y `image/jpeg` antes del cambio.

`scripts/update_aubar_image.py` actualizó únicamente `image_url` e `image_alt`
de `aubar-bot` en Supabase `public`. Se ensayó con rollback y después se aplicó,
con respaldo privado en `backups/` e invariantes de los demás campos de la fila.
El esquema `portfolio_django` no contiene esta ficha y no se modificó.
La API de Render se verificó después y ya devuelve la nueva imagen.

El frontend tiene preparado un encuadre específico (`object-position: center 20%`)
para mantener visible el retrato en el banner de la tarjeta. La compilación pasó;
este ajuste visual requiere publicar el frontend. La URL de imagen del backend
ya está actualizada y no requiere un despliegue de Django.

Publicado el 28 de octubre de 2026 por solicitud del propietario del portfolio.
Fuente: https://github.com/aubarcito48/aubar-bot, revisión
`e8454ea277a1cf00a5168490accfc7d2c6310462`.

## Resultado

- Supabase `public`: Aubar Bot es el cuarto proyecto publicado (`aubar-bot`).
- PostgreSQL local: incorporado después de los dos proyectos que ya existían.
- Asociadas Python, C++, Arduino y ESP32. Se agregaron las tres tecnologías
  que faltaban bajo Sistemas embebidos, conservando las tecnologías anteriores.
- Repositorio del proyecto enlazado; no se inventó una demo web para el hardware.
- Imagen del propio repositorio con URL fijada a la revisión verificada.
- No se modificó el proyecto físico, su firmware ni la carpeta `botbar`.

La API de Render devolvió HTTP 200 y `count=4`, incluida la nueva ficha con su
imagen y tecnologías. La imagen devolvió HTTP 200 y `image/png`. El propietario
confirmó que la tarjeta se ve correctamente en el portfolio publicado.

## Integridad de los datos

Se generaron respaldos previos privados en `backups/`, ignorados por Git.
La carga se ejecutó dentro de transacciones con esquema explícito y bloqueo
acotado. Se comprobó que las filas anteriores permanecieran iguales, que no
se alteraran tablas ajenas a la carga y que el esquema `portfolio_django` de
Supabase permaneciera sin cambios. No hubo cambios de esquema, RLS, usuarios
ni permisos.

La repetición del comando conservó los mismos registros y relaciones. Un
ensayo local sin `--apply` verificó la reversión antes de la carga definitiva.
Tres pruebas aisladas con SQLite en memoria comprobaron idempotencia,
protección de ediciones existentes y traducción sin modificar URLs. La carga
real y sus invariantes se verificaron también contra PostgreSQL.

Evidencias sin credenciales:

- `reports/aubar-bot-local-publication.json`
- `reports/aubar-bot-supabase-publication.json`

## Idiomas y despliegue

La descripción original está en español. Se incorporaron la traducción de la
ficha y de Sistemas embebidos a `portfolio/localization.py`.

**Pendiente:** publicar estos cambios del backend para que la nueva ficha se
traduzca con `?lang=en`. Hasta entonces la API online mantiene el texto español
también en inglés, salvo las etiquetas que ya estaban traducidas.

No hace falta desplegar el frontend para mostrar el proyecto: las tarjetas
se cargan desde la API. Los cambios de contenido posteriores pueden realizarse
desde Django Admin; el comando de carga rechaza sobrescribir ediciones distintas.

## Comandos de carga

La carga ya se ejecutó; no es necesario repetirla.

```powershell
# Ensayo local: copia previa, carga, verificación y rollback.
.\.venv\Scripts\python.exe scripts/publish_aubar_project.py --target local

# Aplicar en local o Supabase, solo cuando corresponda.
.\.venv\Scripts\python.exe scripts/publish_aubar_project.py --target local --apply
.\.venv\Scripts\python.exe scripts/publish_aubar_project.py --target supabase --apply
```

El script usa los settings explícitos de cada destino y no imprime secretos.
El comando base también exige `--schema public` o `--schema portfolio_django`;
seleccionar otro esquema representa otro destino, no una copia del publicado.


## Reparación de imagen · 27 de noviembre de 2026

La URL fijada al repositorio de Aubar Bot devolvía HTTP 404. Se publicó una copia idéntica de la foto (54.902 bytes) en `cv-proyecto/public/assets/aubar-retrato-esp32.jpg`, commit `aa4c8a1` del frontend, desplegado en Vercel. La ficha pública ahora usa `/assets/aubar-retrato-esp32.jpg?v=1`; la versión evita una respuesta HTML previamente almacenada para la ruta nueva.

`scripts/update_aubar_image.py` se ensayó con rollback y se aplicó con respaldo privado. Solo cambió `image_url` de `public.portfolio_proyecto` para `aubar-bot`. La página publicada se verificó con Chromium: imagen cargada, 451 × 808 píxeles, misma fotografía y encuadre.
