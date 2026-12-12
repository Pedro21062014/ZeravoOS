#!/usr/bin/env bash
# ZeravoOS Calamares Launcher — automatically matches the active system Dark/Light theme
# and enforces clean Fusion Qt rendering so text is always crisp and legible.
set -e

BRAND_DIR="/etc/calamares/branding/zeravos"
SCHEME=$(gsettings get org.gnome.desktop.interface color-scheme 2>/dev/null | tr -d "'" || echo "prefer-dark")

if [[ "$SCHEME" == *"dark"* ]]; then
    MODE="dark"
else
    MODE="light"
fi

sudo -n bash -c "
if [ '$MODE' = 'light' ] && [ -f '$BRAND_DIR/stylesheet-light.qss' ]; then
    cp -f '$BRAND_DIR/stylesheet-light.qss' '$BRAND_DIR/stylesheet.qss'
    sed -i 's|sidebarBackground:.*|sidebarBackground:    \"#e9ecf4\"|' '$BRAND_DIR/branding.desc'
    sed -i 's|sidebarText:.*|sidebarText:          \"#4b5563\"|' '$BRAND_DIR/branding.desc'
    sed -i 's|sidebarTextSelect:.*|sidebarTextSelect:    \"#111827\"|' '$BRAND_DIR/branding.desc'
    sed -i 's|sidebarTextHighlight:.*|sidebarTextHighlight: \"#0a84ff\"|' '$BRAND_DIR/branding.desc'
elif [ -f '$BRAND_DIR/stylesheet-dark.qss' ]; then
    cp -f '$BRAND_DIR/stylesheet-dark.qss' '$BRAND_DIR/stylesheet.qss'
    sed -i 's|sidebarBackground:.*|sidebarBackground:    \"#12141c\"|' '$BRAND_DIR/branding.desc'
    sed -i 's|sidebarText:.*|sidebarText:          \"#9ca3af\"|' '$BRAND_DIR/branding.desc'
    sed -i 's|sidebarTextSelect:.*|sidebarTextSelect:    \"#ffffff\"|' '$BRAND_DIR/branding.desc'
    sed -i 's|sidebarTextHighlight:.*|sidebarTextHighlight: \"#0a84ff\"|' '$BRAND_DIR/branding.desc'
fi
" 2>/dev/null || true

exec sudo -E env QT_STYLE_OVERRIDE=Fusion QT_QPA_PLATFORMTHEME= calamares -style fusion "$@"
