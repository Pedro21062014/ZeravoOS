#!/bin/bash
MARKER="$HOME/.config/.zeravos-initialized"

# Always ensure wallpaper is applied to active monitors
for prop in $(xfconf-query -c xfce4-desktop -l 2>/dev/null | grep "last-image"); do
    xfconf-query -c xfce4-desktop -p "$prop" -s "/usr/share/backgrounds/zeravos/zeravos-cupertino.jpg" 2>/dev/null || true
done

if [ ! -f "$MARKER" ]; then
    mkdir -p "$HOME/.config/plank/dock1/launchers"
    cp -f /etc/xdg/plank/launchers/*.dockitem "$HOME/.config/plank/dock1/launchers/" 2>/dev/null || true
    if command -v dconf >/dev/null 2>&1 && [ -f /etc/xdg/plank/dock.ini ]; then
        dconf load / < /etc/xdg/plank/dock.ini || true
    fi

    # Add desktop installer icon in Live session
    if [ -d /cdrom/casper ]; then
        DESKTOP_DIR=$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")
        mkdir -p "$DESKTOP_DIR"
        if [ -f /usr/share/applications/calamares.desktop ]; then
            cp /usr/share/applications/calamares.desktop "$DESKTOP_DIR/Instalar-ZeravoOS.desktop"
            chmod +x "$DESKTOP_DIR/Instalar-ZeravoOS.desktop"
            gio set "$DESKTOP_DIR/Instalar-ZeravoOS.desktop" metadata::trusted true 2>/dev/null || true
        fi
    fi

    touch "$MARKER"
fi

# Start Plank after dconf & launchers are guaranteed to be in place
if ! pgrep -x plank >/dev/null 2>&1; then
    plank &
fi
