import os
import shutil
import subprocess
import sys

asar_path = os.path.expanduser("~/Documentos/Antigravity-x64/resources/app.asar")
temp_extract = "/tmp/agy_master_extract"
temp_repack = "/tmp/agy_master_repack.asar"

if not os.path.exists(asar_path):
    print(f"❌ No se encontró {asar_path}")
    sys.exit(1)

if os.path.exists(temp_extract):
    shutil.rmtree(temp_extract)
if os.path.exists(temp_repack):
    os.remove(temp_repack)

print("1. Extrayendo app.asar...")
subprocess.run(["npx", "--yes", "@electron/asar", "extract", asar_path, temp_extract], check=True)

main_path = os.path.join(temp_extract, "dist", "main.js")
ipc_path = os.path.join(temp_extract, "dist", "ipcHandlers.js")
preload_path = os.path.join(temp_extract, "dist", "preload.js")

# --- 1. Verificar remote-debugging-port en main.js (solo agregar si no existe) ---
with open(main_path, "r") as f:
    main_code = f.read()

if "'remote-debugging-port'" not in main_code:
    print("2. Agregando remote-debugging-port en main.js...")
    switch_code = "electron_1.app.commandLine.appendSwitch('remote-debugging-port', '0');\n"
    target = "electron_1.app.commandLine.appendSwitch('disable-blink-features', 'AutomationControlled');"
    if target in main_code:
        main_code = main_code.replace(target, switch_code + target, 1)
        with open(main_path, "w") as f:
            f.write(main_code)
    else:
        print("⚠️ No se encontró punto de inserción en main.js; se omite sin riesgo.")
else:
    print("2. main.js ya soporta remote-debugging-port de forma nativa.")

# --- 2. Parchear ipcHandlers.js: Canal IPC asíncrono (y síncrono fallback) para leer wallpaper.css ---
print("3. Parcheando ipcHandlers.js con canal 'agy:get-wallpaper-css'...")
with open(ipc_path, "r") as f:
    ipc_code = f.read()

ipc_hook = """    // === Canal IPC seguro para leer wallpaper.css ===
    electron_1.ipcMain.removeHandler?.('agy:get-wallpaper-css');
    electron_1.ipcMain.handle('agy:get-wallpaper-css', async () => {
        try {
            const os = require('os');
            const path = require('path');
            const fsSync = require('fs');
            const p = path.join(os.homedir(), '.gemini', 'antigravity', 'custom', 'wallpaper.css');
            return fsSync.existsSync(p) ? fsSync.readFileSync(p, 'utf-8') : '';
        } catch (_) {
            return '';
        }
    });"""

if "'agy:get-wallpaper-css'" not in ipc_code:
    anchor = "function registerIpcHandlers(storageManager) {"
    if anchor not in ipc_code:
        anchor = "electron_1.ipcMain.handle('storage:get-items'"
    if anchor not in ipc_code:
        print("❌ Error: No se encontró un ancla segura en ipcHandlers.js. Abortando sin modificar app.asar.")
        shutil.rmtree(temp_extract, ignore_errors=True)
        sys.exit(1)

    if anchor == "function registerIpcHandlers(storageManager) {":
        ipc_code = ipc_code.replace(anchor, anchor + "\n" + ipc_hook, 1)
    else:
        ipc_code = ipc_code.replace(anchor, ipc_hook + "\n    " + anchor, 1)

    with open(ipc_path, "w") as f:
        f.write(ipc_code)

# --- 3. Parchear preload.js: Inyección asíncrona no bloqueante (cero deadlocks en arranque) ---
print("4. Parcheando preload.js con inyección asíncrona segura...")
with open(preload_path, "r") as f:
    preload_code = f.read()

for marker in [
    "// ============================================================================\n// SISTEMA PERMANENTE DE WALLPAPER GLASSMORPHISM",
    "// ============================================================================\n// SISTEMA PERMANENTE DE WALLPAPER CYBERPUNK",
]:
    if marker in preload_code:
        preload_code = preload_code[:preload_code.find(marker)]

preload_patch = """
// ============================================================================
// SISTEMA PERMANENTE DE WALLPAPER CYBERPUNK / GLASSMORPHISM (SAFE ASYNC V3)
// ============================================================================
(function() {
    try {
        const STYLE_ID = 'agy-wallpaper-css';
        let cachedCss = '';
        let fetching = false;

        function applyCachedStyle() {
            try {
                if (!cachedCss) return;
                const doc = typeof document !== 'undefined' ? document : (globalThis.document || null);
                if (!doc) return;
                const target = doc.head || doc.documentElement;
                if (!target) return;

                let existing = doc.getElementById(STYLE_ID);
                if (existing) {
                    if (existing.textContent !== cachedCss) existing.textContent = cachedCss;
                    return;
                }

                const style = doc.createElement('style');
                style.id = STYLE_ID;
                style.textContent = cachedCss;
                target.appendChild(style);
            } catch (_) {}
        }

        async function refreshCssAndApply() {
            if (fetching) return;
            fetching = true;
            try {
                if (typeof electron_1 !== 'undefined' && electron_1.ipcRenderer && typeof electron_1.ipcRenderer.invoke === 'function') {
                    const css = await electron_1.ipcRenderer.invoke('agy:get-wallpaper-css');
                    if (css && css !== cachedCss) {
                        cachedCss = css;
                    }
                }
            } catch (_) {
            } finally {
                fetching = false;
            }
            applyCachedStyle();
        }

        void refreshCssAndApply();
        if (typeof window !== 'undefined') {
            window.addEventListener('DOMContentLoaded', () => { applyCachedStyle(); void refreshCssAndApply(); });
            window.addEventListener('load', () => { applyCachedStyle(); void refreshCssAndApply(); });
        }

        function setupObserver() {
            try {
                const doc = typeof document !== 'undefined' ? document : (globalThis.document || null);
                if (!doc || !doc.documentElement) return;
                const Obs = typeof MutationObserver !== 'undefined' ? MutationObserver : globalThis.MutationObserver;
                if (typeof Obs === 'function') {
                    const observer = new Obs(() => {
                        if (cachedCss && !doc.getElementById(STYLE_ID)) {
                            applyCachedStyle();
                        }
                    });
                    observer.observe(doc.documentElement, { childList: true, subtree: true });
                }
            } catch (_) {}
        }

        setupObserver();
        setInterval(() => { void refreshCssAndApply(); }, 2500);
    } catch (e) {
        console.error('[Wallpaper Preload] Error:', e);
    }
})();
"""
preload_code = preload_code.rstrip() + "\n" + preload_patch
with open(preload_path, "w") as f:
    f.write(preload_code)

# --- 4. Validación sintáctica de Node.js antes de reempaquetar ---
print("5. Validando sintaxis JS con node --check...")
for js_file in [main_path, ipc_path, preload_path]:
    subprocess.run(["node", "--check", js_file], check=True)

# --- 5. Reempaquetar preservando app.asar.unpacked (sin inflar app.asar) ---
print("6. Reempaquetando app.asar con @electron/asar (preservando unpacked)...")
pack_cmd = ["npx", "--yes", "@electron/asar", "pack", temp_extract, temp_repack, "--unpack-dir=node_modules/chrome-devtools-mcp"]
subprocess.run(pack_cmd, check=True)

shutil.copy2(temp_repack, asar_path)
shutil.rmtree(temp_extract, ignore_errors=True)
if os.path.exists(temp_repack):
    os.remove(temp_repack)

print(f"🎉 ¡Parche seguro V3 aplicado con éxito en {asar_path} ({os.path.getsize(asar_path)} bytes)!")
