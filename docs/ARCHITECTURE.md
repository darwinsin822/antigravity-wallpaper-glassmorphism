# Arquitectura del Arnés de Persistencia y Rendimiento (V3.2)

## Introducción

Google Antigravity 2.0 (v2.38–v2.43+) es una aplicación **Electron** con `contextIsolation: true` que sirve su interfaz SPA localmente mediante `language_server` en `127.0.0.1`. Para personalizar fondos y temas sin comprometer el arranque ni el rendimiento bajo renderizado por software (`--disable-gpu`), el arnés combina IPC asíncrono con verificación `mtimeMs`, compresión WebP ligera y CSS sin costes de compositor.

## Desafíos Técnicos Resueltos

1. **Anti-deadlock en arranque:** Antigravity 2.38+ removió canales heredados como `storage:get-items-sync`. Llamar `ipcRenderer.sendSync` sin handler registrado congela el renderer al arrancar. Por ello, V3/V3.1 usa exclusivamente **IPC asíncrono** (`ipcMain.handle` / `ipcRenderer.invoke`), validado con `node --check` y preservando `app.asar.unpacked` (`node_modules/chrome-devtools-mcp`) y los flags nativos de `main.js`.
2. **Contraste de Modales, Settings y Barras de Cuota:** Evitar reglas globales `.bg-background { background: transparent }` o `[class*="bg-secondary"]` que transparentan diálogos de configuración (`dialog`, `[role="dialog"]`) u ocultan barras de cuota (`.bg-secondary-foreground`).
3. **Rendimiento bajo `--disable-gpu`:** Desactivar `backdrop-filter: blur(...)` y transiciones en tarjetas con scroll, evitar `text-shadow`, pintar el wallpaper únicamente en `body`, comprimir imágenes a máx. `1600px` en **WebP (`quality=82`)** y verificar `statSync().mtimeMs` por IPC para evitar lecturas de disco redundantes.

## Capas del Arnés V3.1

```mermaid
graph TD
    A["Main Process: ipcHandlers.js"] -->|"ipcMain.handle('agy:get-wallpaper-css') + statSync mtimeMs"| B["Electron IPC"]
    B -->|"Solo transfiere CSS si mtime cambió"| C["Preload: preload.js"]
    C -->|"DOM top-level Hub (sin data:/about:)"| D["style#agy-wallpaper-css en head"]
    C -->|"MutationObserver en head (subtree: false)"| D
    C -->|"Polling cada 5000ms (si !document.hidden)"| B
```

### 1. Canal IPC con caché por `mtimeMs` (`ipcHandlers.js`)
Al recibir `knownMtime` desde el renderer, el proceso principal consulta únicamente `fs.statSync(wallpaper.css).mtimeMs`. Si el archivo no cambió, responde `{ unchanged: true, mtime }` sin leer el disco (~30 bytes en IPC).

### 2. Observer acotado a `<head>` y polling consciente de visibilidad (`preload.js`)
* Filtra únicamente el frame principal de la Hub UI (ignorando `isRemoteWindow`, iframes y URLs `data:`/`about:`).
* `MutationObserver` observa solo `document.head` con `subtree: false`, evitando ejecuciones durante el streaming de mensajes o escritura.
* El refresco cada `10000 ms` se pausa automáticamente cuando `document.hidden` es `true`, y refresca inmediatamente al recuperar `focus`.

### 3. Seguridad e Integridad (`scripts/`)
* Uso obligatorio de `tempfile.TemporaryDirectory` / `tempfile.mkdtemp(prefix="agy_")` (mitigación CWE-377).
* Respaldo automático con verificación criptográfica `backup.sha256` antes de modificar `app.asar`.
* Validación sintáctica (`node --check`) y comprobación de manifiesto (`asar list`) antes de reemplazar el archivo activo.
