# 🖱️ logi-hyprland

[![Platform](https://img.shields.io/badge/platform-Linux-blue?logo=linux&logoColor=white)](https://kernel.org)
[![Python](https://img.shields.io/badge/python-3.8%2B-blue?logo=python&logoColor=white)](https://python.org)
[![WM](https://img.shields.io/badge/WM-Hyprland-purple?logo=wayland&logoColor=white)](https://hyprland.org)
[![Distro](https://img.shields.io/badge/distro-CachyOS%20%2F%20Arch-blue?logo=archlinux&logoColor=white)](https://cachyos.org)
[![Mouse](https://img.shields.io/badge/mouse-Logitech%20M720-darkgray?logo=logitech&logoColor=white)](https://www.logitech.com)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

Mouse gesture daemon que mapea el **botón gesture del Logitech M720** a cambio de workspaces en **Hyprland / Omarchy**.

Sin dependencias de Logitech Options, sin X11, puro evdev en Wayland.

---

## ¿Cómo funciona?

```
┌─────────────────────────────────────────────────────────┐
│                      M720 (evdev)                        │
│                                                          │
│  [Gesture BTN pressed]  ──→  start tracking REL_X       │
│  [Mouse moved left]     ──→  x_accum  -= delta           │
│  [Mouse moved right]    ──→  x_accum  += delta           │
│  [Gesture BTN released] ──→  evaluate gesture            │
└────────────────────────────────┬────────────────────────┘
                                 │
              ┌──────────────────┴──────────────────┐
              │                                     │
     x > +80px (→)                        x < -80px (←)
              │                                     │
    hyprctl dispatch                     hyprctl dispatch
    workspace e+1                        workspace e-1
              │                                     │
         [ next WS ]                          [ prev WS ]
```

El daemon corre como **servicio systemd de usuario**, se inicia con la sesión gráfica y se reinicia automáticamente si falla.

---

## Requisitos

| Dependencia | Paquete (Arch/CachyOS) |
|-------------|------------------------|
| Python 3.8+ | `python` |
| python-evdev | `python-evdev` |
| Hyprland | `hyprland` |
| Grupo `input` | `sudo usermod -aG input $USER` |

---

## Instalación

```bash
# Clona el repo (o ya lo tienes aquí)
git clone <repo-url> ~/Repos/logi-hyprland
cd ~/Repos/logi-hyprland

# Instala dependencias + registra el servicio systemd
bash install.sh
```

El script hace:
1. `pacman -S python-evdev`
2. Copia `logi-hyprland.service` a `~/.config/systemd/user/`
3. `systemctl --user enable --now logi-hyprland`

> **Nota:** si acabas de agregarte al grupo `input`, cierra sesión y vuelve a entrar antes de correr el servicio.

---

## Uso

Una vez instalado, el daemon corre en segundo plano automáticamente.

| Gesto | Acción |
|-------|--------|
| Mantén **botón gesture** + mueve **→ derecha** | Workspace siguiente |
| Mantén **botón gesture** + mueve **← izquierda** | Workspace anterior |

El movimiento mínimo requerido es **80px** (configurable).

---

## Configuración

Edita las constantes al inicio de `mouse_gestures.py`:

```python
DEVICE_NAME  = "Logitech M720 Triathlon"  # nombre del dispositivo en evdev
GESTURE_BTN  = 275                         # código del botón gesture (BTN_SIDE)
THRESHOLD_PX = 80                          # px mínimos para disparar el gesto
```

Después de editar, reinicia el servicio:

```bash
systemctl --user restart logi-hyprland
```

---

## Troubleshooting

### El gesto no hace nada

El código de botón puede variar. Corre el modo detección:

```bash
python3 ~/Repos/logi-hyprland/mouse_gestures.py --detect
```

Presiona cada botón del mouse. La salida se ve así:

```
  code= 275  name=BTN_SIDE   DOWN
  code= 275  name=BTN_SIDE   UP
  code= 276  name=BTN_EXTRA  DOWN
```

Anota el `code` del botón gesture y actualiza `GESTURE_BTN` en `mouse_gestures.py`.

---

### El servicio no arranca

```bash
# Ver logs
journalctl --user -u logi-hyprland -f

# Estado
systemctl --user status logi-hyprland
```

Causas comunes:
- Mouse desconectado al iniciar → se reconecta solo cuando vuelve el dispositivo
- Usuario no está en grupo `input` → `sudo usermod -aG input $USER` + reiniciar sesión

---

### Verificar que el mouse es detectado

```bash
python3 -c "
import evdev
for p in evdev.list_devices():
    d = evdev.InputDevice(p)
    print(d.path, d.name)
" | grep -i logi
```

---

## Gestión del servicio

```bash
systemctl --user status logi-hyprland     # estado
systemctl --user restart logi-hyprland    # reiniciar
systemctl --user stop logi-hyprland       # detener
systemctl --user disable logi-hyprland    # deshabilitar autostart
journalctl --user -u logi-hyprland -f     # logs en vivo
```

---

## Archivos

```
logi-hyprland/
├── mouse_gestures.py      # daemon principal + modo --detect
├── logi-hyprland.service   # unidad systemd de usuario
├── install.sh             # instalación automática
└── README.md              # este archivo
```

---

## Licencia

MIT — haz lo que quieras.
