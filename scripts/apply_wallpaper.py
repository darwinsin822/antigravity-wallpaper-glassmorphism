#!/usr/bin/env python3
"""
apply_wallpaper.py - Gestor de Wallpapers Glassmorphism para Google Antigravity IDE
Soporte para directrices XDG, distribuciones Debian/Ubuntu/Mint y Arch Linux (AUR).
Autor original: DarwinSin (darwinsin822)
Refactorización de compatibilidad y portabilidad: Kineyo
Licencia: MIT

Uso:
    python3 apply_wallpaper.py "/ruta/a/la/imagen.jpg"
    python3 apply_wallpaper.py --list
"""

import os
import sys
import json
import base64
import argparse
import urllib.request
from PIL import Image
import io

try:
    from paths import get_wallpaper_dirs, get_devtools_port_file, get_custom_css_path
except ImportError:
    from scripts.paths import get_wallpaper_dirs, get_devtools_port_file, get_custom_css_path

try:
    import asyncio
    import websockets
    WEBSOCKETS_AVAILABLE = True
except ImportError:
    WEBSOCKETS_AVAILABLE = False

CUSTOM_CSS_PATH = get_custom_css_path()

def generate_cyberpunk_css(data_uri, wallpaper_name):
    return f"""/* ======================================================================
   Antigravity IDE — Futuristic Cyberpunk High-Tech Theme
   Theme: Cyberpunk HUD & Neon Glassmorphism
   Wallpaper: {wallpaper_name}
   ====================================================================== */

:root {{
  --primary: #00f0ff !important;
  --primary-foreground: #020617 !important;
  --cyber-magenta: #ff0055 !important;
  --cyber-yellow: #ffe600 !important;
  --cyber-cyan: #00f0ff !important;
  --background: rgba(8, 12, 22, 0.70) !important;
  --color-background: rgba(8, 12, 22, 0.70) !important;
  --sidebar: rgba(6, 9, 18, 0.82) !important;
  --color-sidebar-secondary: rgba(10, 15, 28, 0.78) !important;
  --card: rgba(10, 15, 28, 0.82) !important;
  --color-card: rgba(10, 15, 28, 0.82) !important;
  --agy-wallpaper-scrim: linear-gradient(180deg, rgba(5, 7, 15, 0.40) 0%, rgba(8, 12, 22, 0.65) 100%) !important;
}}

/* Limpieza de contenedores anidados para evitar multiplicación de opacidades y oscurecimiento */
.agy-shell,
.agy-sheet,
[data-split-root],
[data-testid="aux-pane-split"],
[data-testid="aux-pane-split"] > div,
.flex-1.flex.min-h-0,
.flex-1.flex.min-h-0 > div {{
  background-color: transparent !important;
  backdrop-filter: none !important;
  -webkit-backdrop-filter: none !important;
}}

/* Fondo Cyberpunk con wallpaper */
html,
body {{
  background: #05070f !important;
  background-image: url("{data_uri}") !important;
  background-size: cover !important;
  background-position: center center !important;
  background-attachment: fixed !important;
  background-repeat: no-repeat !important;
}}

/* Scrim con viñeta para máxima nitidez y profundidad */
body::before {{
  content: "" !important;
  position: fixed !important;
  top: 0 !important;
  left: 0 !important;
  right: 0 !important;
  bottom: 0 !important;
  background: radial-gradient(circle at center, rgba(4, 7, 16, 0.50) 0%, rgba(2, 4, 12, 0.80) 100%) !important;
  pointer-events: none !important;
  z-index: 0 !important;
}}

/* Solo el contenedor raíz de pantalla completa debe ser transparente para mostrar el wallpaper */
div.h-screen.w-screen.bg-background,
#root > .bg-background,
body > div > .bg-background {{
  background-color: transparent !important;
}}

/* Encabezados pegajosos (sticky) y tarjetas de comandos con bg-background */
div.sticky.bg-background,
[class*="sticky"][class*="bg-background"] {{
  background-color: rgba(6, 10, 20, 0.94) !important;
  border-bottom: 1px solid rgba(0, 240, 255, 0.18) !important;
}}

[class*="group/run-command"].bg-background,
.rounded-lg.border.bg-background {{
  background-color: rgba(8, 13, 25, 0.92) !important;
  border-color: rgba(0, 240, 255, 0.25) !important;
}}

/* Modales, Configuraciones (Settings), Diálogos, Popovers y Menús: alto contraste sin sobrecarga de blur por software */
dialog,
[role="dialog"],
[role="alertdialog"],
[aria-modal="true"],
[data-radix-popper-content-wrapper] > *,
.bg-popover,
[class*="bg-popover"],
[role="menu"],
[role="listbox"] {{
  background-color: rgba(6, 10, 20, 0.96) !important;
  border: 1px solid rgba(0, 240, 255, 0.35) !important;
  box-shadow: 0 18px 44px rgba(0, 0, 0, 0.85) !important;
}}

[role="dialog"] .bg-background,
[role="dialog"] [class*="bg-background"],
dialog .bg-background,
dialog [class*="bg-background"],
[aria-modal="true"] .bg-background,
[aria-modal="true"] [class*="bg-background"],
[role="dialog"] .agy-sheet {{
  background-color: rgba(6, 10, 20, 0.96) !important;
}}

/* Oscurecer el fondo detrás de los modales/configuraciones para evitar cruce visual */
[data-state="open"].fixed.inset-0,
.fixed.inset-0[class*="bg-black"],
.fixed.inset-0[class*="backdrop"] {{
  background-color: rgba(2, 4, 10, 0.78) !important;
}}

/* Sidebar Cyberpunk HUD con borde de neón cian */
.bg-sidebar,
[class*="bg-sidebar"],
[data-testid="sidebar"] {{
  background-color: rgba(6, 9, 18, 0.88) !important;
  border-right: 1px solid rgba(0, 240, 255, 0.22) !important;
}}

/* Panel principal y área de chat */
.agy-sheet,
.browser-hole-opaque {{
  background-color: rgba(6, 9, 16, 0.55) !important;
}}

/* Tarjetas HUD de mensajes y diálogos (optimizadas para 60fps sin backdrop-filter en scroll) */
[class*="bg-card"],
[class*="bg-muted"]:not(.h-1):not(.h-1\\.5):not(.h-2),
.bg-secondary,
div.group\\/message {{
  background-color: rgba(8, 13, 25, 0.88) !important;
  border: 1px solid rgba(0, 240, 255, 0.22) !important;
  border-radius: 8px !important;
  transition: border-color 0.15s ease !important;
}}

/* Barras de progreso de cuota de modelos (Model Quota) y tooltips */
.h-1.bg-muted,
.h-1\\.5.bg-muted,
.h-2.bg-muted {{
  background-color: rgba(255, 255, 255, 0.14) !important;
  border: none !important;
  box-shadow: none !important;
}}

.bg-secondary-foreground {{
  background-color: #00f0ff !important;
  border: none !important;
}}

[role="tooltip"],
.react-tooltip {{
  background-color: rgba(6, 10, 20, 0.98) !important;
  color: #f8fafc !important;
  border: 1px solid rgba(0, 240, 255, 0.45) !important;
  z-index: 99999 !important;
}}

div.group\\/message:hover {{
  border-color: rgba(0, 240, 255, 0.40) !important;
}}

/* Tipografía nítida sin text-shadow masivo en spans de código/chat */
.text-foreground,
[class*="text-foreground"],
p, span, li {{
  color: #f8fafc !important;
}}

.text-secondary-foreground,
[class*="text-secondary-foreground"],
.text-muted-foreground {{
  color: #cbd5e1 !important;
}}

/* Encabezados y títulos con resplandor cian */
h1, h2, h3, h4, [class*="font-semibold"] {{
  color: #ffffff !important;
  letter-spacing: 0.02em !important;
}}

h1, h2 {{
  text-shadow: 0 0 10px rgba(0, 240, 255, 0.4) !important;
}}

/* Terminal de código: Bloques de código pre y code */
pre {{
  background-color: rgba(4, 7, 15, 0.94) !important;
  border: 1px solid rgba(0, 240, 255, 0.25) !important;
  border-left: 3px solid #00f0ff !important;
  border-radius: 6px !important;
}}

code {{
  color: #38bdf8 !important;
}}

/* Caja de entrada / Prompt terminal Cyberpunk */
textarea,
input,
[contenteditable="true"] {{
  background-color: rgba(7, 11, 22, 0.92) !important;
  color: #ffffff !important;
  border: 1px solid rgba(0, 240, 255, 0.40) !important;
  border-radius: 8px !important;
  transition: border-color 0.15s ease !important;
}}

textarea:focus,
input:focus,
[contenteditable="true"]:focus {{
  border-color: #00f0ff !important;
  box-shadow: 0 0 12px rgba(0, 240, 255, 0.35) !important;
  outline: none !important;
}}

/* Botones con estilo Cyberpunk Neón */
button[class*="bg-primary"],
.bg-primary {{
  background: linear-gradient(135deg, #00f0ff 0%, #00b8d4 100%) !important;
  color: #030712 !important;
  font-weight: 600 !important;
  border: 1px solid #00f0ff !important;
}}

button[class*="bg-primary"]:hover,
.bg-primary:hover {{
  background: linear-gradient(135deg, #38bdf8 0%, #00f0ff 100%) !important;
}}

/* Scrollbars Cyberpunk Neón */
::-webkit-scrollbar {{
  width: 6px !important;
  height: 6px !important;
}}

::-webkit-scrollbar-track {{
  background: rgba(4, 6, 12, 0.6) !important;
}}

::-webkit-scrollbar-thumb {{
  background: linear-gradient(180deg, #00f0ff, #ff0055) !important;
  border-radius: 4px !important;
}}

::-webkit-scrollbar-thumb:hover {{
  background: #00f0ff !important;
  box-shadow: 0 0 10px #00f0ff !important;
}}

/* Badges y chips de estado */
[class*="badge"],
[class*="tag"] {{
  border: 1px solid rgba(0, 240, 255, 0.35) !important;
  background-color: rgba(0, 240, 255, 0.08) !important;
  color: #00f0ff !important;
}}

/* Separadores y bordes sutiles transparentes estilo glass */
.bg-border,
.border-border,
[class*="border-border"] {{
  border-color: rgba(0, 240, 255, 0.15) !important;
}}
"""

def generate_glassmorphism_css(data_uri, wallpaper_name):
    return f"""/* ======================================================================
   Antigravity IDE — Wallpaper Glassmorphism & High-Contrast Readability
   Wallpaper: {wallpaper_name}
   ====================================================================== */

:root {{
  --background: rgba(12, 14, 18, 0.65) !important;
  --color-background: rgba(12, 14, 18, 0.65) !important;
  --sidebar: rgba(14, 16, 22, 0.72) !important;
  --color-sidebar-secondary: rgba(18, 20, 28, 0.70) !important;
  --card: rgba(16, 18, 24, 0.70) !important;
  --color-card: rgba(16, 18, 24, 0.70) !important;
  --agy-wallpaper-scrim: rgba(8, 10, 14, 0.45) !important;
}}

/* Limpieza de fondos anidados para evitar multiplicación de opacidades y oscurecimiento */
.agy-shell,
.agy-sheet,
[data-split-root],
[data-testid="aux-pane-split"],
[data-testid="aux-pane-split"] > div,
.flex-1.flex.min-h-0,
.flex-1.flex.min-h-0 > div {{
  background-color: transparent !important;
  backdrop-filter: none !important;
  -webkit-backdrop-filter: none !important;
}}

/* Fondo base de la ventana y HTML */
html,
body {{
  background: #080a10 !important;
  background-image: url("{data_uri}") !important;
  background-size: cover !important;
  background-position: center center !important;
  background-attachment: fixed !important;
  background-repeat: no-repeat !important;
}}

/* Capa de contraste adaptativo (Scrim) para proteger legibilidad de sintaxis */
body::before {{
  content: "" !important;
  position: fixed !important;
  top: 0 !important;
  left: 0 !important;
  right: 0 !important;
  bottom: 0 !important;
  background: var(--agy-wallpaper-scrim) !important;
  pointer-events: none !important;
  z-index: 0 !important;
}}

/* Solo el contenedor raíz de pantalla completa debe ser transparente para mostrar el wallpaper */
div.h-screen.w-screen.bg-background,
#root > .bg-background,
body > div > .bg-background {{
  background-color: transparent !important;
}}

/* Modales, Configuraciones (Settings), Diálogos y Popovers con alto contraste */
dialog,
[role="dialog"],
[role="alertdialog"],
[aria-modal="true"],
[data-radix-popper-content-wrapper] > *,
.bg-popover,
[class*="bg-popover"],
[role="menu"],
[role="listbox"],
[role="dialog"] .bg-background,
[role="dialog"] [class*="bg-background"],
dialog .bg-background,
div.sticky.bg-background {{
  background-color: rgba(12, 16, 24, 0.96) !important;
  backdrop-filter: blur(20px) !important;
  -webkit-backdrop-filter: blur(20px) !important;
}}

/* Sidebar y navegación con Glassmorphism suave */
.bg-sidebar,
[class*="bg-sidebar"],
[data-testid="sidebar"] {{
  background-color: rgba(10, 14, 24, 0.78) !important;
  backdrop-filter: blur(16px) !important;
  -webkit-backdrop-filter: blur(16px) !important;
}}

/* Panel principal y área de conversación: translúcido pero con contraste para lectura */
.agy-sheet,
.browser-hole-opaque {{
  background-color: rgba(9, 12, 18, 0.45) !important;
}}

/* Tarjetas de mensajes, bloques y diálogos: legibilidad 100% nítida */
[class*="bg-card"],
[class*="bg-muted"]:not(.h-1):not(.h-1\\.5):not(.h-2),
.bg-secondary,
div.group\\/message {{
  background-color: rgba(14, 18, 28, 0.82) !important;
  border-color: rgba(255, 255, 255, 0.12) !important;
  backdrop-filter: blur(12px) !important;
  -webkit-backdrop-filter: blur(12px) !important;
}}

/* Tipografía de alto contraste */
.text-foreground,
[class*="text-foreground"],
p, span, h1, h2, h3, h4, h5, h6, li, pre, code {{
  color: #f8fafc !important;
  text-shadow: 0 1px 2px rgba(0, 0, 0, 0.85) !important;
}}

.text-secondary-foreground,
[class*="text-secondary-foreground"],
.text-muted-foreground {{
  color: #94a3b8 !important;
}}

/* Encabezados y títulos */
h1, h2, h3, h4, [class*="font-semibold"] {{
  color: #ffffff !important;
}}

/* Bloques de código pre/code */
pre, code {{
  background-color: rgba(10, 13, 22, 0.90) !important;
  border-color: rgba(56, 189, 248, 0.25) !important;
  color: #e2e8f0 !important;
}}

/* Caja de entrada / prompt de chat */
textarea,
input,
[contenteditable="true"] {{
  background-color: rgba(12, 16, 26, 0.88) !important;
  color: #ffffff !important;
  border: 1px solid rgba(56, 189, 248, 0.40) !important;
  backdrop-filter: blur(14px) !important;
}}

/* Separadores y bordes sutiles transparentes estilo glass */
.bg-border,
.border-border,
[class*="border-border"] {{
  border-color: rgba(255, 255, 255, 0.08) !important;
}}
"""

def generate_nature_css(data_uri, wallpaper_name):
    return f"""/* ======================================================================
   Antigravity IDE — Snoopy in Nature Glassmorphism Theme
   Theme: Bosque & Pradera (verde esmeralda, luz cálida y cristal)
   Wallpaper: {wallpaper_name}
   ====================================================================== */

:root {{
  --primary: #8fd694 !important;
  --primary-foreground: #10241a !important;
  --nature-leaf: #8fd694 !important;
  --nature-sun: #f2c14e !important;
  --nature-moss: #5aab66 !important;
  --background: rgba(10, 26, 18, 0.40) !important;
  --color-background: rgba(10, 26, 18, 0.40) !important;
  --sidebar: rgba(8, 22, 15, 0.80) !important;
  --color-sidebar-secondary: rgba(12, 30, 20, 0.78) !important;
  --card: rgba(12, 32, 21, 0.86) !important;
  --color-card: rgba(12, 32, 21, 0.86) !important;
  --agy-wallpaper-scrim: radial-gradient(ellipse at 48% 42%, rgba(6, 20, 12, 0.02) 0%, rgba(6, 20, 12, 0.18) 62%, rgba(4, 14, 8, 0.38) 100%) !important;
}}

/* Limpieza de contenedores anidados para evitar multiplicación de opacidades */
.agy-shell,
.agy-sheet,
[data-split-root],
[data-testid="aux-pane-split"],
[data-testid="aux-pane-split"] > div,
.flex-1.flex.min-h-0,
.flex-1.flex.min-h-0 > div {{
  background-color: transparent !important;
  backdrop-filter: none !important;
  -webkit-backdrop-filter: none !important;
}}

/* Fondo de pradera con wallpaper */
html,
body {{
  background: #0a1a10 !important;
  background-image: url("{data_uri}") !important;
  background-size: cover !important;
  background-position: center center !important;
  background-attachment: fixed !important;
  background-repeat: no-repeat !important;
}}

/* Scrim natural: viñeta suave que mantiene visible a Snoopy y da contraste al texto */
body::before {{
  content: "" !important;
  position: fixed !important;
  top: 0 !important;
  left: 0 !important;
  right: 0 !important;
  bottom: 0 !important;
  background: var(--agy-wallpaper-scrim) !important;
  pointer-events: none !important;
  z-index: 0 !important;
}}

/* Solo el contenedor raíz de pantalla completa debe ser transparente */
div.h-screen.w-screen.bg-background,
#root > .bg-background,
body > div > .bg-background {{
  background-color: transparent !important;
}}

/* Encabezados pegajosos (sticky) con cristal verde bosque */
div.sticky.bg-background,
[class*="sticky"][class*="bg-background"] {{
  background-color: rgba(9, 24, 16, 0.92) !important;
  backdrop-filter: blur(16px) !important;
  -webkit-backdrop-filter: blur(16px) !important;
  border-bottom: 1px solid rgba(143, 214, 148, 0.20) !important;
}}

[class*="group/run-command"].bg-background,
.rounded-lg.border.bg-background {{
  background-color: rgba(11, 28, 18, 0.90) !important;
  border-color: rgba(143, 214, 148, 0.28) !important;
  backdrop-filter: blur(14px) !important;
  -webkit-backdrop-filter: blur(14px) !important;
}}

/* Modales, Configuraciones, Diálogos y Popovers: vidrio bosque de alto contraste */
dialog,
[role="dialog"],
[role="alertdialog"],
[aria-modal="true"],
[data-radix-popper-content-wrapper] > *,
.bg-popover,
[class*="bg-popover"],
[role="menu"],
[role="listbox"] {{
  background-color: rgba(9, 24, 16, 0.97) !important;
  backdrop-filter: blur(24px) !important;
  -webkit-backdrop-filter: blur(24px) !important;
  border: 1px solid rgba(143, 214, 148, 0.32) !important;
  box-shadow: 0 24px 64px rgba(0, 0, 0, 0.82), 0 0 24px rgba(143, 214, 148, 0.10) !important;
}}

[role="dialog"] .bg-background,
[role="dialog"] [class*="bg-background"],
dialog .bg-background,
dialog [class*="bg-background"],
[aria-modal="true"] .bg-background,
[aria-modal="true"] [class*="bg-background"],
[role="dialog"] .agy-sheet {{
  background-color: rgba(9, 24, 16, 0.97) !important;
}}

/* Oscurecer suavemente el fondo detrás de modales */
[data-state="open"].fixed.inset-0,
.fixed.inset-0[class*="bg-black"],
.fixed.inset-0[class*="backdrop"] {{
  background-color: rgba(3, 12, 7, 0.62) !important;
  backdrop-filter: blur(6px) !important;
  -webkit-backdrop-filter: blur(6px) !important;
}}

/* Sidebar de cristal esmeralda */
.bg-sidebar,
[class*="bg-sidebar"],
[data-testid="sidebar"] {{
  background-color: rgba(8, 22, 15, 0.88) !important;
  backdrop-filter: blur(18px) !important;
  -webkit-backdrop-filter: blur(18px) !important;
  border-right: 1px solid rgba(143, 214, 148, 0.22) !important;
  box-shadow: 2px 0 18px rgba(10, 40, 20, 0.20) !important;
}}

/* Panel principal y área de chat */
.agy-sheet,
.browser-hole-opaque {{
  background-color: rgba(8, 22, 14, 0.20) !important;
}}

/* Tarjetas de mensajes, bloques y diálogos: legibilidad 100% nítida */
[class*="bg-card"],
[class*="bg-muted"]:not(.h-1):not(.h-1\\.5):not(.h-2),
.bg-secondary,
div.group\\/message {{
  background-color: rgba(12, 32, 21, 0.84) !important;
  border: 1px solid rgba(143, 214, 148, 0.22) !important;
  border-radius: 12px !important;
  backdrop-filter: blur(14px) !important;
  -webkit-backdrop-filter: blur(14px) !important;
  box-shadow: 0 6px 22px rgba(0, 0, 0, 0.38), inset 0 0 12px rgba(143, 214, 148, 0.03) !important;
  transition: border-color 0.2s ease, box-shadow 0.2s ease !important;
}}

/* Barras de progreso de cuota de modelos y tooltips */
.h-1.bg-muted,
.h-1\\.5.bg-muted,
.h-2.bg-muted {{
  background-color: rgba(255, 255, 255, 0.16) !important;
  border: none !important;
  backdrop-filter: none !important;
  -webkit-backdrop-filter: none !important;
  box-shadow: none !important;
}}

.bg-secondary-foreground {{
  background-color: #8fd694 !important;
  box-shadow: 0 0 8px rgba(143, 214, 148, 0.55) !important;
  border: none !important;
}}

[role="tooltip"],
.react-tooltip {{
  background-color: rgba(8, 22, 14, 0.98) !important;
  color: #eef7ea !important;
  border: 1px solid rgba(143, 214, 148, 0.42) !important;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.78) !important;
  z-index: 99999 !important;
}}

div.group\\/message:hover {{
  border-color: rgba(143, 214, 148, 0.40) !important;
  box-shadow: 0 6px 26px rgba(0, 0, 0, 0.42), inset 0 0 15px rgba(143, 214, 148, 0.05) !important;
}}

/* Tipografía cálida de alto contraste */
.text-foreground,
[class*="text-foreground"],
p, span, li {{
  color: #f2f7ee !important;
  text-shadow: 0 1px 2px rgba(0, 0, 0, 0.85) !important;
}}

.text-secondary-foreground,
[class*="text-secondary-foreground"],
.text-muted-foreground {{
  color: #c2d8bd !important;
}}

/* Encabezados con acento vegetal */
h1, h2, h3, h4, [class*="font-semibold"] {{
  color: #ffffff !important;
  letter-spacing: 0.01em !important;
}}

h1, h2 {{
  text-shadow: 0 1px 8px rgba(20, 60, 30, 0.55) !important;
}}

/* Bloques de código */
pre {{
  background-color: rgba(6, 18, 11, 0.94) !important;
  border: 1px solid rgba(143, 214, 148, 0.22) !important;
  border-left: 3px solid #8fd694 !important;
  border-radius: 8px !important;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.5) !important;
}}

code {{
  color: #a9e7a6 !important;
}}

/* Caja de entrada / prompt de chat */
textarea,
input,
[contenteditable="true"] {{
  background-color: rgba(9, 26, 16, 0.90) !important;
  color: #ffffff !important;
  border: 1px solid rgba(143, 214, 148, 0.40) !important;
  border-radius: 10px !important;
  backdrop-filter: blur(16px) !important;
  box-shadow: inset 0 1px 3px rgba(0, 0, 0, 0.45) !important;
  transition: all 0.25s ease !important;
}}

textarea:focus,
input:focus,
[contenteditable="true"]:focus {{
  border-color: #a9e7a6 !important;
  box-shadow: 0 0 16px rgba(143, 214, 148, 0.40), inset 0 0 8px rgba(143, 214, 148, 0.12) !important;
  outline: none !important;
}}

/* Botones principales con degradado hoja */
button[class*="bg-primary"],
.bg-primary {{
  background: linear-gradient(135deg, #a9e7a6 0%, #5aab66 100%) !important;
  color: #0c1f13 !important;
  font-weight: 600 !important;
  border: 1px solid #8fd694 !important;
  box-shadow: 0 0 12px rgba(143, 214, 148, 0.30) !important;
  transition: all 0.2s ease !important;
}}

button[class*="bg-primary"]:hover,
.bg-primary:hover {{
  background: linear-gradient(135deg, #c3f0bf 0%, #6cc070 100%) !important;
  box-shadow: 0 0 20px rgba(143, 214, 148, 0.50) !important;
  transform: translateY(-1px) !important;
}}

/* Scrollbars bosque */
::-webkit-scrollbar {{
  width: 6px !important;
  height: 6px !important;
}}

::-webkit-scrollbar-track {{
  background: rgba(5, 15, 9, 0.60) !important;
}}

::-webkit-scrollbar-thumb {{
  background: linear-gradient(180deg, #8fd694, #3f8457) !important;
  border-radius: 4px !important;
}}

::-webkit-scrollbar-thumb:hover {{
  background: #a9e7a6 !important;
  box-shadow: 0 0 10px #8fd694 !important;
}}

/* Badges y chips */
[class*="badge"],
[class*="tag"] {{
  border: 1px solid rgba(143, 214, 148, 0.34) !important;
  background-color: rgba(143, 214, 148, 0.10) !important;
  color: #a9e7a6 !important;
}}

/* Separadores y bordes sutiles estilo cristal */
.bg-border,
.border-border,
[class*="border-border"] {{
  border-color: rgba(180, 225, 180, 0.14) !important;
}}
"""

def optimize_image_to_data_uri(image_path):
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"No existe la imagen: {image_path}")

    with Image.open(image_path) as im:
        # Escalar suavemente a máx. 1920px de ancho para minimizar consumo de RAM, IPC y rasterizado por software
        target_im = im
        if im.width > 1920:
            new_h = int(1920 * im.height / im.width)
            target_im = im.resize((1920, new_h), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        target_im.convert("RGB").save(buf, format="JPEG", quality=88, optimize=True)
        jpeg_bytes = buf.getvalue()
        b64 = base64.b64encode(jpeg_bytes).decode("ascii")
        return f"data:image/jpeg;base64,{b64}"

async def inject_live(css_content):
    port_file = get_devtools_port_file()
    if not os.path.exists(port_file):
        print("ℹ️ Antigravity no tiene puerto DevTools activo (probablemente cerrado). Se cargará al abrir el IDE.")
        return

    try:
        with open(port_file, "r") as pf:
            port = pf.readline().strip()
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/json") as r:
            pages = json.loads(r.read())
        if not pages:
            return
        
        js = f"""
        (function() {{
            var STYLE_ID = 'agy-wallpaper-css';
            var el = document.getElementById(STYLE_ID);
            if (el) el.remove();
            var style = document.createElement('style');
            style.id = STYLE_ID;
            style.textContent = {json.dumps(css_content)};
            (document.head || document.documentElement).appendChild(style);
            return true;
        }})()
        """
        injected = 0
        for p in pages:
            if p.get("type") != "page":
                continue
            ws_url = p.get("webSocketDebuggerUrl")
            if not ws_url:
                continue
            try:
                async with websockets.connect(ws_url, max_size=25*1024*1024, open_timeout=3) as ws:
                    msg = {"id": 1, "method": "Runtime.evaluate", "params": {"expression": js, "returnByValue": True}}
                    await asyncio.wait_for(ws.send(json.dumps(msg)), timeout=3.0)
                    await asyncio.wait_for(ws.recv(), timeout=3.0)
                    injected += 1
            except Exception:
                pass
        print(f"🚀 Wallpaper inyectado en vivo en {injected} vista(s) de Antigravity.")
    except Exception as e:
        print(f"ℹ️ Inyección en caliente omitida: {e}")

def main():
    parser = argparse.ArgumentParser(description="Aplica un tema y wallpaper Glassmorphism/Cyberpunk a Google Antigravity IDE.")
    parser.add_argument("image", nargs="?", help="Ruta o nombre del archivo de imagen (JPG, PNG, WebP)")
    parser.add_argument("--theme", choices=["cyberpunk", "glassmorphism", "snoopy-nature"], default="cyberpunk", help="Tema estético a aplicar ('cyberpunk' predeterminado, 'glassmorphism' o 'snoopy-nature')")
    parser.add_argument("--list", action="store_true", help="Lista las imágenes disponibles en las carpetas de imágenes detectadas")
    args = parser.parse_args()

    wallpaper_dirs = get_wallpaper_dirs()

    if args.list:
        if not wallpaper_dirs:
            print("❌ No se detectaron carpetas de imágenes en el sistema.")
            return
        found_any = False
        for wdir in wallpaper_dirs:
            if os.path.exists(wdir):
                files = [f for f in sorted(os.listdir(wdir)) if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))]
                if files:
                    found_any = True
                    print(f"📁 Wallpapers en {wdir}:")
                    for f in files:
                        print(f"  • {f}")
        if not found_any:
            print(f"ℹ️ No se encontraron imágenes en las carpetas inspeccionadas: {', '.join(wallpaper_dirs)}")
        return

    target_image = args.image
    if not target_image:
        if args.theme == "cyberpunk":
            # Buscar automáticamente wallpaper cyberpunk por defecto
            for wdir in wallpaper_dirs:
                candidate = os.path.join(wdir, "cyberpunk_futuristic_city.jpg")
                if os.path.exists(candidate):
                    target_image = candidate
                    break

    if not target_image:
        parser.print_help()
        sys.exit(1)

    image_path = os.path.abspath(os.path.expanduser(target_image))
    if not os.path.exists(image_path):
        # Buscar en las carpetas de imágenes detectadas (XDG / Pictures / etc.)
        found = False
        for wdir in wallpaper_dirs:
            alt_path = os.path.join(wdir, target_image)
            if os.path.exists(alt_path):
                image_path = alt_path
                found = True
                break
        if not found:
            print(f"❌ Error: La imagen '{target_image}' no fue encontrada.")
            print(f"🔍 Carpetas inspeccionadas: {', '.join(wallpaper_dirs)}")
            sys.exit(1)

    print(f"🎨 Tema seleccionado: {args.theme.upper()}")
    print(f"🖼️ Procesando wallpaper: {os.path.basename(image_path)}...")
    data_uri = optimize_image_to_data_uri(image_path)
    
    if args.theme == "cyberpunk":
        css_content = generate_cyberpunk_css(data_uri, os.path.basename(image_path))
    elif args.theme == "snoopy-nature":
        css_content = generate_nature_css(data_uri, os.path.basename(image_path))
    else:
        css_content = generate_glassmorphism_css(data_uri, os.path.basename(image_path))

    os.makedirs(os.path.dirname(CUSTOM_CSS_PATH), exist_ok=True)
    with open(CUSTOM_CSS_PATH, "w") as f:
        f.write(css_content)
    print(f"✅ Estilo persistente guardado en: {CUSTOM_CSS_PATH}")

    if WEBSOCKETS_AVAILABLE:
        asyncio.run(inject_live(css_content))
    else:
        print("ℹ️ websockets no disponible. El cambio será visible al reiniciar Antigravity.")

    print(f"✨ ¡Tema {args.theme.capitalize()} y Wallpaper establecidos con éxito!")

if __name__ == "__main__":
    main()
