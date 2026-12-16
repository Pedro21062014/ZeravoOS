#!/usr/bin/env bash
# ZeravoOS Calamares Browser Installer
# Runs inside the target installed system chroot after unpackfs/packages.
# Brave is already pre-installed offline; other browsers are downloaded from
# their official repositories when internet is available, pinned to the Dock,
# and set as the system default browser.
set -e

CHOICE="${1:-brave}"
export DEBIAN_FRONTEND=noninteractive

LOG="/var/log/zeravos-browser-install.log"
exec > >(tee -a "$LOG") 2>&1

echo "[ZeravoOS] Navegador selecionado no instalador: $CHOICE"

DESKTOP_ID="brave-browser.desktop"

set_default_and_dock() {
    local desk="$1"
    echo "[ZeravoOS] Configurando $desk como navegador padrão e fixando no Dock..."

    # Update Dock favorite-apps in dconf defaults
    if [ -f /etc/dconf/db/local.d/00-zeravos-macos ]; then
        sed -i "s|'brave-browser.desktop'|'$desk'|g" /etc/dconf/db/local.d/00-zeravos-macos
        dconf update 2>/dev/null || true
    fi

    # Set default browser in mimeapps.list for /etc/skel and all created users
    local mime_block="[Default Applications]
text/html=${desk}
x-scheme-handler/http=${desk}
x-scheme-handler/https=${desk}
x-scheme-handler/about=${desk}
x-scheme-handler/unknown=${desk}
application/xhtml+xml=${desk}"

    mkdir -p /etc/skel/.config
    printf '%s\n' "$mime_block" > /etc/skel/.config/mimeapps.list

    for uhome in /home/*; do
        [ -d "$uhome" ] || continue
        local uname
        uname=$(basename "$uhome")
        mkdir -p "$uhome/.config"
        printf '%s\n' "$mime_block" > "$uhome/.config/mimeapps.list"
        chown -R "$uname:$uname" "$uhome/.config" 2>/dev/null || true
    done
}

if [ "$CHOICE" = "brave" ]; then
    set_default_and_dock "brave-browser.desktop"
    exit 0
fi

# Verify internet connectivity before attempting online browser download
if ! curl -fsSLI --max-time 8 https://deb.debian.org >/dev/null 2>&1 && \
   ! curl -fsSLI --max-time 8 https://archive.ubuntu.com >/dev/null 2>&1; then
    echo "[ZeravoOS] Sem conexão com a internet durante a instalação; mantendo Brave Browser offline."
    set_default_and_dock "brave-browser.desktop"
    exit 0
fi

case "$CHOICE" in
    chrome)
        echo "[ZeravoOS] Baixando Google Chrome oficial (.deb)..."
        if curl -fsSL --retry 2 --max-time 180 \
            -o /tmp/google-chrome.deb \
            "https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb"; then
            apt-get update -qq || true
            if apt-get install -y /tmp/google-chrome.deb; then
                DESKTOP_ID="google-chrome.desktop"
            fi
            rm -f /tmp/google-chrome.deb
        fi
        ;;

    firefox)
        echo "[ZeravoOS] Instalando Mozilla Firefox oficial (.deb via packages.mozilla.org)..."
        install -d -m 0755 /etc/apt/keyrings
        if curl -fsSL https://packages.mozilla.org/apt/repo-signing-key.gpg -o /etc/apt/keyrings/packages.mozilla.org.asc; then
            echo "deb [signed-by=/etc/apt/keyrings/packages.mozilla.org.asc] https://packages.mozilla.org/apt mozilla main" \
                > /etc/apt/sources.list.d/mozilla.list
            cat > /etc/apt/preferences.d/mozilla << 'MOZ_PIN'
Package: *
Pin: origin packages.mozilla.org
Pin-Priority: 1000
MOZ_PIN
            apt-get update -qq
            if apt-get install -y firefox; then
                DESKTOP_ID="firefox.desktop"
            fi
        fi
        ;;

    edge)
        echo "[ZeravoOS] Instalando Microsoft Edge oficial..."
        install -d -m 0755 /etc/apt/keyrings
        if curl -fsSL https://packages.microsoft.com/keys/microsoft.asc | gpg --dearmor -o /etc/apt/keyrings/microsoft.gpg; then
            echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/microsoft.gpg] https://packages.microsoft.com/repos/edge stable main" \
                > /etc/apt/sources.list.d/microsoft-edge.list
            apt-get update -qq
            if apt-get install -y microsoft-edge-stable; then
                DESKTOP_ID="microsoft-edge.desktop"
            fi
        fi
        ;;

    opera)
        echo "[ZeravoOS] Instalando Opera oficial..."
        install -d -m 0755 /etc/apt/keyrings
        if curl -fsSL https://deb.opera.com/archive.key | gpg --dearmor -o /etc/apt/keyrings/opera.gpg; then
            echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/opera.gpg] https://deb.opera.com/opera-stable/ stable non-free" \
                > /etc/apt/sources.list.d/opera-stable.list
            echo "opera-stable opera-stable/add-deb-source boolean true" | debconf-set-selections || true
            apt-get update -qq
            if apt-get install -y opera-stable; then
                DESKTOP_ID="opera.desktop"
            fi
        fi
        ;;
esac

set_default_and_dock "$DESKTOP_ID"
exit 0
