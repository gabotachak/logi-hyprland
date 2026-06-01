#!/usr/bin/env bash
set -e

echo "==> Installing python-evdev..."
sudo pacman -S --needed --noconfirm python-evdev

echo "==> Installing systemd user service..."
mkdir -p ~/.config/systemd/user
cp "$(dirname "$0")/logi-hyprland.service" ~/.config/systemd/user/logi-hyprland.service

systemctl --user daemon-reload
systemctl --user enable --now logi-hyprland.service

echo ""
echo "Done. Check status with:"
echo "  systemctl --user status logi-hyprland"
echo ""
echo "If gesture button doesn't work, find the correct button code with:"
echo "  python3 ~/Repos/logi-hyprland/mouse_gestures.py --detect"
echo "Then edit GESTURE_BTN in mouse_gestures.py and restart the service."
