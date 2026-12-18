#!/usr/bin/env python3
"""
patch_antigravity.py - Parche de persistencia seguro V3 para Antigravity IDE
Usa IPC asíncrono no bloqueante (ipcMain.handle + ipcRenderer.invoke), valida la
sintaxis JS con Node antes de empaquetar, preserva app.asar.unpacked y no toca main.js.
"""

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
from datetime import datetime

try:
    from paths import find_antigravity_asar, get_backup_base_dir, get_candidate_asar_paths
except ImportError:
    from scripts.paths import find_antigravity_asar, get_backup_base_dir, get_candidate_asar_paths


def calculate_sha256(filepath):
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def backup_clean_asar(asar_path):
    """Guarda un respaldo SHA-256 verificado del app.asar original si no existe aún."""
    with open(asar_path, "rb") as f:
        raw = f.read()
    if b"agy:get-wallpaper-css" in raw:
        return None

    backup_base = get_backup_base_dir()
    os.makedirs(backup_base, exist_ok=True)
    current_sha = calculate_sha256(asar_path)

    for existing_sha_file in sorted(os.listdir(backup_base)):
        sha_path = os.path.join(backup_base, existing_sha_file, "backup.sha256")
        if os.path.isfile(sha_path):
            with open(sha_path, "r") as sf:
                if sf.readline().split()[0] == current_sha:
                    return os.path.join(backup_base, existing_sha_file, "app.asar")

    stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S_clean")
    backup_dir = os.path.join(backup_base, stamp)
    os.makedirs(backup_dir, exist_ok=True)
    backup_asar = os.path.join(backup_dir, "app.asar")
    shutil.copy2(asar_path, backup_asar)
    with open(os.path.join(backup_dir, "backup.sha256"), "w") as sf:
        sf.write(f"{current_sha}  {asar_path}\n")
    print(f"💾 Respaldo limpio guardado en: {backup_asar}")
    return backup_asar


def detect_unpacked_dirs(asar_path):
    """Detecta subdirectorios existentes en app.asar.unpacked para preservarlos intactos."""
    unpacked_root = f"{asar_path}.unpacked"
    if not os.path.isdir(unpacked_root):
        return []
    dirs = []
    nm_dir = os.path.join(unpacked_root, "node_modules")
    if os.path.isdir(nm_dir):
        for entry in sorted(os.listdir(nm_dir)):
            rel = f"node_modules/{entry}"
            if os.path.isdir(os.path.join(nm_dir, entry)):
                dirs.append(rel)
    for entry in sorted(os.listdir(unpacked_root)):
        if entry != "node_modules" and os.path.isdir(os.path.join(unpacked_root, entry)):
            dirs.append(entry)
    return dirs


def patch_asar(asar_path):
    temp_extract = "/tmp/agy_master_extract"
    temp_repack = "/tmp/agy_master_repack.asar"
    temp_unpacked = f"{temp_repack}.unpacked"

    for p in (temp_extract, temp_unpacked):
        if os.path.exists(p):
            shutil.rmtree(p)
    if os.path.exists(temp_repack):
        os.remove(temp_repack)

    backup_clean_asar(asar_path)

    print(f"1. Extrayendo {asar_path}...")
    subprocess.run(["npx", "--yes", "@electron/asar", "extract", asar_path, temp_extract], check=True)

    ipc_path = os.path.join(temp_extract, "dist", "ipcHandlers.js")
    preload_path = os.path.join(temp_extract, "dist", "preload.js")
    if not os.path.isfile(ipc_path) or not os.path.isfile(preload_path):
        shutil.rmtree(temp_extract, ignore_errors=True)
        raise RuntimeError("No se encontraron dist/ipcHandlers.js o dist/preload.js dentro de app.asar.")

    # --- 1. Parchear ipcHandlers.js: Canal IPC asíncrono no bloqueante ---
    print("2. Parcheando ipcHandlers.js con canal asíncrono 'agy:get-wallpaper-css'...")
    with open(ipc_path, "r", encoding="utf-8") as f:
        ipc_code = f.read()

    # Limpiar versiones anteriores del hook si existieran
    if "// === Canal IPC" in ipc_code and "agy:get-wallpaper-css" in ipc_code:
        start_marker = ipc_code.find("    // === Canal IPC")
        end_marker = ipc_code.find("});", start_marker)
        if start_marker != -1 and end_marker != -1:
            ipc_code = ipc_code[:start_marker] + "    " + ipc_code[end_marker + 3:].lstrip()

    ipc_hook = """    // === Canal IPC optimizado con verificación mtimeMs (cero lecturas innecesarias) ===
    electron_1.ipcMain.removeHandler?.('agy:get-wallpaper-css');
    electron_1.ipcMain.handle('agy:get-wallpaper-css', async (_event, knownMtime) => {
        try {
            const osMod = require('os');
            const pathMod = require('path');
            const fsSyncMod = require('fs');
            const p = pathMod.join(osMod.homedir(), '.gemini', 'antigravity', 'custom', 'wallpaper.css');
            if (!fsSyncMod.existsSync(p)) return { unchanged: false, mtime: 0, css: '' };
            const mtime = fsSyncMod.statSync(p).mtimeMs;
            if (typeof knownMtime === 'number' && knownMtime === mtime) {
                return { unchanged: true, mtime };
            }
            return { unchanged: false, mtime, css: fsSyncMod.readFileSync(p, 'utf-8') };
        } catch (_) {
            return { unchanged: false, mtime: 0, css: '' };
        }
    });"""

    if "'agy:get-wallpaper-css'" not in ipc_code:
        anchor = "electron_1.ipcMain.handle('storage:get-items'"
        if anchor not in ipc_code:
            shutil.rmtree(temp_extract, ignore_errors=True)
            raise RuntimeError("No se encontró el ancla storage:get-items en ipcHandlers.js. Abortando sin modificar app.asar.")
        ipc_code = ipc_code.replace(anchor, ipc_hook + "\n    " + anchor, 1)

    with open(ipc_path, "w", encoding="utf-8") as f:
        f.write(ipc_code)

    # --- 2. Parchear preload.js: Inyección asíncrona de ultra bajo impacto ---
    print("3. Parcheando preload.js con inyección asíncrona optimizada (mtime + head observer)...")
    with open(preload_path, "r", encoding="utf-8") as f:
        preload_code = f.read()

    for marker in [
        "// ============================================================================\n// SISTEMA PERMANENTE DE WALLPAPER GLASSMORPHISM",
        "// ============================================================================\n// SISTEMA PERMANENTE DE WALLPAPER CYBERPUNK",
    ]:
        if marker in preload_code:
            preload_code = preload_code[:preload_code.find(marker)]

    preload_patch = """
// ============================================================================
// SISTEMA PERMANENTE DE WALLPAPER CYBERPUNK / GLASSMORPHISM (OPTIMIZED V3.1)
// ============================================================================
(function() {
    try {
        if (typeof isRemoteWindow !== 'undefined' && isRemoteWindow) return;
        const g = globalThis;
        if (g.top && g.self && g.top !== g.self) return;
        const loc = g.location;
        if (loc && (loc.protocol === 'data:' || loc.protocol === 'about:')) {
            return;
        }

        const STYLE_ID = 'agy-wallpaper-css';
        let cachedCss = '';
        let knownMtime = -1;
        let fetching = false;

        function applyCachedStyle() {
            try {
                if (!cachedCss) return;
                const doc = typeof document !== 'undefined' ? document : (g.document || null);
                if (!doc) return;
                const target = doc.head || doc.documentElement;
                if (!target) return;

                const existing = doc.getElementById(STYLE_ID);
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
                    const res = await electron_1.ipcRenderer.invoke('agy:get-wallpaper-css', knownMtime);
                    if (res && typeof res === 'object') {
                        if (!res.unchanged && typeof res.css === 'string') {
                            cachedCss = res.css;
                            knownMtime = typeof res.mtime === 'number' ? res.mtime : -1;
                            applyCachedStyle();
                            return;
                        }
                        if (typeof res.mtime === 'number') {
                            knownMtime = res.mtime;
                        }
                    } else if (typeof res === 'string' && res && res !== cachedCss) {
                        cachedCss = res;
                        applyCachedStyle();
                        return;
                    }
                }
            } catch (_) {
            } finally {
                fetching = false;
            }
            const doc = typeof document !== 'undefined' ? document : (g.document || null);
            if (cachedCss && doc && !doc.getElementById(STYLE_ID)) {
                applyCachedStyle();
            }
        }

        void refreshCssAndApply();
        if (typeof g.addEventListener === 'function') {
            g.addEventListener('DOMContentLoaded', () => { applyCachedStyle(); void refreshCssAndApply(); });
            g.addEventListener('load', () => { applyCachedStyle(); void refreshCssAndApply(); });
        }

        function setupObserver() {
            try {
                const doc = typeof document !== 'undefined' ? document : (g.document || null);
                if (!doc) return;
                const obsTarget = doc.head || doc.documentElement;
                if (!obsTarget) return;
                const Obs = typeof MutationObserver !== 'undefined' ? MutationObserver : g.MutationObserver;
                if (typeof Obs === 'function') {
                    const observer = new Obs(() => {
                        if (cachedCss && !doc.getElementById(STYLE_ID)) {
                            applyCachedStyle();
                        }
                    });
                    // Solo observar hijos directos de <head> evita disparos en cada token del chat
                    observer.observe(obsTarget, { childList: true, subtree: false });
                }
            } catch (_) {}
        }

        setupObserver();
        setInterval(() => {
            const doc = typeof document !== 'undefined' ? document : (g.document || null);
            if (doc && doc.hidden) return;
            void refreshCssAndApply();
        }, 5000);
    } catch (e) {
        console.error('[Wallpaper Preload] Error:', e);
    }
})();
"""
    preload_code = preload_code.rstrip() + "\n" + preload_patch
    with open(preload_path, "w", encoding="utf-8") as f:
        f.write(preload_code)

    # --- 3. Validación sintáctica JS antes de reempaquetar ---
    print("4. Validando sintaxis JS con node --check...")
    for js_file in [ipc_path, preload_path]:
        subprocess.run(["node", "--check", js_file], check=True)

    # --- 4. Reempaquetar preservando app.asar.unpacked ---
    print("5. Reempaquetando app.asar con @electron/asar (preservando unpacked)...")
    pack_cmd = ["npx", "--yes", "@electron/asar", "pack", temp_extract, temp_repack]
    unpacked_dirs = detect_unpacked_dirs(asar_path)
    if unpacked_dirs:
        if len(unpacked_dirs) == 1:
            pack_cmd.append(f"--unpack-dir={unpacked_dirs[0]}")
        else:
            pack_cmd.append(f"--unpack-dir={{{','.join(unpacked_dirs)}}}")
    subprocess.run(pack_cmd, check=True)

    orig_entries = set(subprocess.check_output(["npx", "--yes", "@electron/asar", "list", asar_path], text=True).splitlines())
    new_entries = set(subprocess.check_output(["npx", "--yes", "@electron/asar", "list", temp_repack], text=True).splitlines())
    missing_files = [
        e for e in (orig_entries - new_entries)
        if not os.path.isdir(os.path.join(temp_extract, e.lstrip("/")))
    ]
    if missing_files:
        shutil.rmtree(temp_extract, ignore_errors=True)
        shutil.rmtree(temp_unpacked, ignore_errors=True)
        os.remove(temp_repack)
        raise RuntimeError(f"Faltan {len(missing_files)} archivo(s) en app.asar reempaquetado: {missing_files[:5]}; abortando.")

    shutil.copy2(temp_repack, asar_path)
    shutil.rmtree(temp_extract, ignore_errors=True)
    shutil.rmtree(temp_unpacked, ignore_errors=True)
    if os.path.exists(temp_repack):
        os.remove(temp_repack)

    print(f"🎉 ¡Parche seguro V3 aplicado con éxito en {asar_path} ({os.path.getsize(asar_path)} bytes)!")


def main():
    parser = argparse.ArgumentParser(description="Parchea app.asar de Antigravity IDE de forma segura para cargar wallpaper.css.")
    parser.add_argument("--asar-path", dest="asar_path", default=None, help="Ruta manual a resources/app.asar")
    args = parser.parse_args()

    asar_path = find_antigravity_asar(args.asar_path)
    if not asar_path:
        print("❌ Error: No se encontró resources/app.asar.")
        for cand in get_candidate_asar_paths():
            print(f"  • {cand}")
        sys.exit(1)

    patch_asar(asar_path)


if __name__ == "__main__":
    main()
