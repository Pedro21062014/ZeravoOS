#!/usr/bin/env bash
set -euo pipefail

# ZeravoOS 24.04 LTS (macOS Cupertino Edition - GNOME 46) — ISO Builder
# Builds a live & installable hybrid (BIOS + UEFI) Ubuntu 24.04 LTS ISO.

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BUILD_DIR="${BUILD_DIR:-/tmp/zeravos-build}"
CHROOT="$BUILD_DIR/chroot"
ISO_DIR="$BUILD_DIR/iso"
THEME_CACHE="$BUILD_DIR/themes"
OUT_DIR="${OUT_DIR:-$REPO_DIR/dist}"
OUT_ISO="$OUT_DIR/ZeravoOS-24.04-amd64.iso"

if [ "$(id -u)" -ne 0 ]; then
    echo "Este script precisa ser executado como root (use sudo)."
    exit 1
fi

log() {
    echo -e "\n\033[1;36m[ZeravoOS]\033[0m $*"
}

cleanup() {
    log "Limpando pontos de montagem do chroot..."
    for mnt in "$CHROOT/dev/pts" "$CHROOT/dev" "$CHROOT/proc" "$CHROOT/sys" "$CHROOT/run"; do
        if mountpoint -q "$mnt" 2>/dev/null; then
            umount -lf "$mnt" || true
        fi
    done
}
trap cleanup EXIT

mkdir -p "$BUILD_DIR" "$ISO_DIR/casper" "$ISO_DIR/boot/grub" "$THEME_CACHE" "$OUT_DIR"

# 1. Debootstrap base Ubuntu 24.04 (noble)
if [ ! -f "$CHROOT/etc/os-release" ]; then
    log "Executando debootstrap Ubuntu 24.04 LTS (noble)..."
    debootstrap --arch=amd64 --variant=minbase noble "$CHROOT" http://archive.ubuntu.com/ubuntu/
else
    log "Chroot existente encontrado em $CHROOT, reutilizando base..."
fi

# Configure APT sources
cat > "$CHROOT/etc/apt/sources.list" << 'EOF'
deb http://archive.ubuntu.com/ubuntu/ noble main restricted universe multiverse
deb http://archive.ubuntu.com/ubuntu/ noble-updates main restricted universe multiverse
deb http://archive.ubuntu.com/ubuntu/ noble-security main restricted universe multiverse
EOF

cp /etc/resolv.conf "$CHROOT/etc/resolv.conf"

# Mount virtual filesystems
for mnt in dev dev/pts proc sys run; do
    mkdir -p "$CHROOT/$mnt"
    if ! mountpoint -q "$CHROOT/$mnt"; then
        if [ "$mnt" = "dev" ]; then
            mount --bind /dev "$CHROOT/dev"
        elif [ "$mnt" = "dev/pts" ]; then
            mount --bind /dev/pts "$CHROOT/dev/pts"
        elif [ "$mnt" = "proc" ]; then
            mount -t proc proc "$CHROOT/proc"
        elif [ "$mnt" = "sys" ]; then
            mount -t sysfs sysfs "$CHROOT/sys"
        elif [ "$mnt" = "run" ]; then
            mount --bind /run "$CHROOT/run"
        fi
    fi
done

# 2. Install kernel, live system (casper), GNOME 46 desktop, and apps inside chroot
log "Instalando kernel, casper, GNOME 46 e aplicativos..."
chroot "$CHROOT" /bin/bash -e << 'CHROOT_EOF'
export DEBIAN_FRONTEND=noninteractive

apt-get update
apt-get install -y --no-install-recommends \
    systemd-sysv \
    sudo \
    locales \
    tzdata \
    kbd \
    console-setup \
    ca-certificates \
    curl \
    wget \
    gnupg \
    lsb-release \
    software-properties-common

# Locale & Timezone (pt_BR.UTF-8 + America/Sao_Paulo)
locale-gen pt_BR.UTF-8 en_US.UTF-8
update-locale LANG=pt_BR.UTF-8 LC_ALL=pt_BR.UTF-8
ln -sf /usr/share/zoneinfo/America/Sao_Paulo /etc/localtime
dpkg-reconfigure -f noninteractive tzdata

# Kernel & Casper Live Boot
apt-get install -y --no-install-recommends \
    linux-image-generic \
    casper \
    discover \
    laptop-detect \
    os-prober \
    grub-pc-bin \
    grub-efi-amd64-bin \
    grub-common \
    network-manager \
    systemd-resolved \
    wireless-tools \
    wpasupplicant \
    zram-config

# GNOME 46 Desktop Environment + Extensions
apt-get install -y --no-install-recommends \
    xorg \
    xserver-xorg-video-all \
    gdm3 \
    gnome-shell \
    gnome-session \
    ubuntu-session \
    nautilus \
    gnome-terminal \
    gnome-control-center \
    gnome-tweaks \
    gnome-shell-extensions \
    gnome-shell-extension-ubuntu-tiling-assistant \
    gnome-shell-extension-appindicator \
    xdg-desktop-portal-gnome \
    xdg-desktop-portal-gtk \
    xdg-user-dirs \
    xdg-utils \
    dconf-cli \
    dbus-x11 \
    dbus-user-session \
    python3-gi \
    gir1.2-gtk-4.0 \
    gir1.2-adw-1 \
    alsa-base \
    alsa-utils \
    alsa-ucm-conf \
    rtkit \
    pipewire-audio \
    pipewire-pulse \
    pipewire-alsa \
    wireplumber \
    libspa-0.2-bluetooth \
    pulseaudio-utils \
    gstreamer1.0-pipewire \
    gstreamer1.0-alsa \
    bluez \
    bluez-obexd \
    gnome-bluetooth-sendto \
    power-profiles-daemon \
    brightnessctl \
    gnome-keyring \
    libpam-gnome-keyring \
    fprintd \
    libpam-fprintd \
    libfido2-1 \
    pamu2fcfg \
    libpam-u2f \
    network-manager-gnome \
    policykit-desktop-privileges \
    gvfs \
    gvfs-backends \
    gtk2-engines-murrine \
    fonts-inter \
    fonts-jetbrains-mono \
    fonts-noto-color-emoji \
    plymouth \
    plymouth-themes \
    yaru-theme-icon \
    adwaita-icon-theme \
    papirus-icon-theme \
    librsvg2-common

# Remove XFCE/LightDM/Plank/ubuntu-dock/legacy pulseaudio if upgrading an existing chroot
apt-get purge -y lightdm lightdm-gtk-greeter plank xfce4 xfce4-panel xfdesktop4 xfwm4 gnome-shell-extension-ubuntu-dock pulseaudio 2>/dev/null || true

# Apps + Calamares Installer
apt-get install -y --no-install-recommends \
    calamares \
    calamares-settings-ubuntu-common \
    gparted \
    gnome-snapshot \
    gnome-disk-utility \
    gnome-calculator \
    gnome-text-editor \
    eog \
    evince \
    gnome-system-monitor \
    gnome-clocks \
    gnome-calendar \
    gnome-weather \
    gnome-characters \
    file-roller \
    vlc \
    timeshift \
    clamav \
    clamav-freshclam \
    clamtk \
    ufw \
    gnome-software \
    gnome-software-plugin-flatpak \
    flatpak \
    htop \
    neofetch \
    xclip \
    xdotool \
    libnotify-bin \
    zsh \
    git \
    nano \
    unzip

# Configure ZeravoOS Security defaults: UFW Firewall enabled (deny incoming, allow outgoing)
# and ClamAV Freshclam automatic daily virus-definition updates
if [ -f /etc/ufw/ufw.conf ]; then
    sed -i 's/^ENABLED=.*/ENABLED=yes/' /etc/ufw/ufw.conf
fi
if [ -f /etc/default/ufw ]; then
    sed -i 's/^DEFAULT_INPUT_POLICY=.*/DEFAULT_INPUT_POLICY="DROP"/' /etc/default/ufw
    sed -i 's/^DEFAULT_OUTPUT_POLICY=.*/DEFAULT_OUTPUT_POLICY="ACCEPT"/' /etc/default/ufw
fi
systemctl enable ufw >/dev/null 2>&1 || true

if [ -f /etc/clamav/freshclam.conf ]; then
    if grep -qE '^[#[:space:]]*Checks[[:space:]]+' /etc/clamav/freshclam.conf; then
        sed -i -E 's|^[#[:space:]]*Checks[[:space:]]+.*|Checks 1|' /etc/clamav/freshclam.conf
    else
        echo "Checks 1" >> /etc/clamav/freshclam.conf
    fi
fi
systemctl enable clamav-freshclam >/dev/null 2>&1 || true
mkdir -p /var/lib/zeravos
echo "daily" > /var/lib/zeravos/av-schedule
chmod 0644 /var/lib/zeravos/av-schedule
# Pre-fetch ClamAV virus definitions into the ISO when network is available (best-effort)
freshclam --quiet || true

# Remove Firefox if present and install Brave Browser
apt-get purge -y firefox firefox-l10n-pt-br 2>/dev/null || true
rm -f /etc/apt/sources.list.d/mozilla.list /etc/apt/preferences.d/mozilla
curl -fsSLo /usr/share/keyrings/brave-browser-archive-keyring.gpg https://brave-browser-apt-release.s3.brave.com/brave-browser-archive-keyring.gpg
echo "deb [signed-by=/usr/share/keyrings/brave-browser-archive-keyring.gpg] https://brave-browser-apt-release.s3.brave.com/ stable main" > /etc/apt/sources.list.d/brave-browser-release.list
apt-get update
apt-get install -y --no-install-recommends brave-browser

# Ensure NetworkManager manages all devices and desktop users can connect to Wi-Fi with password prompt
mkdir -p /etc/NetworkManager/conf.d /etc/polkit-1/rules.d
: > /etc/NetworkManager/conf.d/10-globally-managed-devices.conf
cat > /etc/polkit-1/rules.d/50-zeravos-network.rules << 'POLKIT_NM_EOF'
polkit.addRule(function(action, subject) {
    if (action.id.indexOf("org.freedesktop.NetworkManager.") === 0 &&
        subject.local && subject.active &&
        (subject.isInGroup("sudo") || subject.isInGroup("netdev") || subject.isInGroup("plugdev"))) {
        return polkit.Result.YES;
    }
});
POLKIT_NM_EOF

# Fast, clean reboot/shutdown (avoid 90s systemd stop-job hangs in Live mode)
mkdir -p /etc/systemd/system.conf.d
cat > /etc/systemd/system.conf.d/90-zeravos-fast-shutdown.conf << 'SD_FAST_EOF'
[Manager]
DefaultTimeoutStopSec=5s
SD_FAST_EOF

# Bluetooth stability: prevent random disconnects (disable btusb USB autosuspend + BlueZ reconnect policy)
mkdir -p /etc/modprobe.d /etc/bluetooth
cat > /etc/modprobe.d/zeravos-bluetooth.conf << 'BT_MOD_EOF'
options btusb enable_autosuspend=n
BT_MOD_EOF

if [ -f /etc/bluetooth/main.conf ]; then
    sed -i 's/^#\?AutoEnable=.*/AutoEnable=true/' /etc/bluetooth/main.conf
    sed -i 's/^#\?FastConnectable=.*/FastConnectable=true/' /etc/bluetooth/main.conf
    sed -i 's/^#\?ControllerMode\s*=.*/ControllerMode = dual/' /etc/bluetooth/main.conf
    sed -i 's/^#\?JustWorksRepairing\s*=.*/JustWorksRepairing = always/' /etc/bluetooth/main.conf
    sed -i 's/^#\?ReconnectAttempts=.*/ReconnectAttempts=7/' /etc/bluetooth/main.conf
    sed -i 's/^#\?ReconnectIntervals=.*/ReconnectIntervals=1, 2, 4, 8, 16, 32, 64/' /etc/bluetooth/main.conf
fi

# Enable services (system + PipeWire/WirePlumber user audio/Bluetooth stack)
systemctl enable NetworkManager systemd-resolved
systemctl enable bluetooth power-profiles-daemon 2>/dev/null || true
systemctl --global enable pipewire.socket pipewire-pulse.socket wireplumber.service 2>/dev/null || true
ln -sf /lib/systemd/system/gdm.service /etc/systemd/system/display-manager.service
echo "/usr/sbin/gdm3" > /etc/X11/default-display-manager
systemctl set-default graphical.target
CHROOT_EOF

# 3. Install WhiteSur macOS GTK/Libadwaita/GNOME-Shell Theme, Icon Theme, and Cursors
log "Baixando e instalando temas macOS WhiteSur (GTK3, Libadwaita GTK4, GNOME Shell, Ícones, Cursores)..."
if [ ! -d "$THEME_CACHE/WhiteSur-gtk-theme" ]; then
    git clone --depth=1 https://github.com/vinceliuice/WhiteSur-gtk-theme.git "$THEME_CACHE/WhiteSur-gtk-theme"
fi
if [ ! -d "$THEME_CACHE/WhiteSur-icon-theme" ]; then
    git clone --depth=1 https://github.com/vinceliuice/WhiteSur-icon-theme.git "$THEME_CACHE/WhiteSur-icon-theme"
fi
if [ ! -d "$THEME_CACHE/WhiteSur-cursors" ]; then
    git clone --depth=1 https://github.com/vinceliuice/WhiteSur-cursors.git "$THEME_CACHE/WhiteSur-cursors"
fi

mkdir -p "$CHROOT/usr/share/themes" "$CHROOT/usr/share/icons"
tar -xf "$THEME_CACHE/WhiteSur-gtk-theme/release/WhiteSur-Dark.tar.xz" -C "$CHROOT/usr/share/themes"
tar -xf "$THEME_CACHE/WhiteSur-gtk-theme/release/WhiteSur-Light.tar.xz" -C "$CHROOT/usr/share/themes"
"$THEME_CACHE/WhiteSur-icon-theme/install.sh" -d "$CHROOT/usr/share/icons" || true
cp -r "$THEME_CACHE/WhiteSur-cursors/dist" "$CHROOT/usr/share/icons/WhiteSur-cursors"

# 4. Copy ZeravoOS Assets, Plymouth, Calamares, and GNOME macOS Config
log "Aplicando identidade visual ZeravoOS (Wallpapers, Plymouth, Calamares, GNOME macOS Cupertino)..."

# Wallpapers & Logos
mkdir -p "$CHROOT/usr/share/backgrounds/zeravos" "$CHROOT/usr/share/pixmaps" "$CHROOT/usr/share/gnome-background-properties" "$CHROOT/usr/share/icons/hicolor/256x256/apps"
cp "$REPO_DIR/assets/wallpapers/"*.jpg "$CHROOT/usr/share/backgrounds/zeravos/"
cp "$REPO_DIR/config/desktop/gnome/zeravos-wallpapers.xml" "$CHROOT/usr/share/gnome-background-properties/zeravos-wallpapers.xml"
cp "$REPO_DIR/assets/logo/"*.png "$CHROOT/usr/share/pixmaps/"
cp "$REPO_DIR/assets/logo/zeravos-logo.png" "$CHROOT/usr/share/icons/hicolor/256x256/apps/zeravos-logo.png"
chroot "$CHROOT" gtk-update-icon-cache -f /usr/share/icons/hicolor 2>/dev/null || true

# Casper live session configuration (must be written BEFORE update-initramfs)
cat > "$CHROOT/etc/casper.conf" << 'CASPER_EOF'
export USERNAME="zeravo"
export USERFULLNAME="ZeravoOS Live"
export HOST="zeravo"
export BUILD_SYSTEM="Ubuntu"
export FLAVOUR="ZeravoOS"
CASPER_EOF

# Plymouth boot splash
mkdir -p "$CHROOT/usr/share/plymouth/themes/zeravos"
cp "$REPO_DIR/config/plymouth/zeravos.plymouth" "$CHROOT/usr/share/plymouth/themes/zeravos/"
cp "$REPO_DIR/config/plymouth/zeravos.script" "$CHROOT/usr/share/plymouth/themes/zeravos/"
cp "$REPO_DIR/config/plymouth/progress-bg.png" "$CHROOT/usr/share/plymouth/themes/zeravos/"
cp "$REPO_DIR/config/plymouth/progress-fg.png" "$CHROOT/usr/share/plymouth/themes/zeravos/"
cp "$REPO_DIR/assets/logo/zeravos-boot.png" "$CHROOT/usr/share/plymouth/themes/zeravos/"

chroot "$CHROOT" /bin/bash -e << 'PLYMOUTH_EOF'
update-alternatives --install /usr/share/plymouth/themes/default.plymouth default.plymouth /usr/share/plymouth/themes/zeravos/zeravos.plymouth 200
update-alternatives --set default.plymouth /usr/share/plymouth/themes/zeravos/zeravos.plymouth
update-initramfs -u -k all
PLYMOUTH_EOF

# Install GNOME 46 Extensions: Dash2Dock Animated, Magic Lamp, Desktop Cube & Wobbly Windows
log "Instalando extensões GNOME 46 (Dash2Dock, Magic Lamp, Cubo 3D, Janelas Gelatina)..."
EXT_DIR="$CHROOT/usr/share/gnome-shell/extensions"
mkdir -p "$EXT_DIR" "$THEME_CACHE/extensions"

D2D_UUID="dash2dock-lite@icedman.github.com"
LAMP_UUID="compiz-alike-magic-lamp-effect@hermes83.github.com"
CUBE_UUID="desktop-cube@schneegans.github.com"
WOBBLY_UUID="compiz-windows-effect@hermes83.github.com"

if [ ! -f "$THEME_CACHE/extensions/d2d.zip" ]; then
    curl -fsSL "https://extensions.gnome.org/download-extension/${D2D_UUID}.shell-extension.zip?version_tag=71180" -o "$THEME_CACHE/extensions/d2d.zip"
fi
if [ ! -f "$THEME_CACHE/extensions/lamp.zip" ]; then
    curl -fsSL "https://extensions.gnome.org/download-extension/${LAMP_UUID}.shell-extension.zip?version_tag=76122" -o "$THEME_CACHE/extensions/lamp.zip"
fi
if [ ! -f "$THEME_CACHE/extensions/cube.zip" ]; then
    curl -fsSL "https://extensions.gnome.org/download-extension/${CUBE_UUID}.shell-extension.zip?version_tag=76156" -o "$THEME_CACHE/extensions/cube.zip"
fi
if [ ! -f "$THEME_CACHE/extensions/wobbly.zip" ]; then
    curl -fsSL "https://extensions.gnome.org/download-extension/${WOBBLY_UUID}.shell-extension.zip?version_tag=67396" -o "$THEME_CACHE/extensions/wobbly.zip"
fi

rm -rf "$EXT_DIR/$D2D_UUID" "$EXT_DIR/$LAMP_UUID" "$EXT_DIR/$CUBE_UUID" "$EXT_DIR/$WOBBLY_UUID"
mkdir -p "$EXT_DIR/$D2D_UUID" "$EXT_DIR/$LAMP_UUID" "$EXT_DIR/$CUBE_UUID" "$EXT_DIR/$WOBBLY_UUID"
unzip -q -o "$THEME_CACHE/extensions/d2d.zip" -d "$EXT_DIR/$D2D_UUID"
unzip -q -o "$THEME_CACHE/extensions/lamp.zip" -d "$EXT_DIR/$LAMP_UUID"
unzip -q -o "$THEME_CACHE/extensions/cube.zip" -d "$EXT_DIR/$CUBE_UUID"
unzip -q -o "$THEME_CACHE/extensions/wobbly.zip" -d "$EXT_DIR/$WOBBLY_UUID"

# Keep left/right vertical dock below the GNOME top bar so the Workspace switcher is never covered
python3 - "$EXT_DIR/$D2D_UUID/dock.js" << 'D2D_PATCH_EOF'
import sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
old = """      let m = this.getMonitor();
      if (!m) {
        return false;
      }"""
new = """      let m = this.getMonitor();
      if (!m) {
        return false;
      }
      if (this.isVertical() && Main.layoutManager.panelBox && Main.layoutManager.panelBox.visible) {
        let topOffset = Main.layoutManager.panelBox.height || 0;
        if (topOffset > 0 && m === Main.layoutManager.primaryMonitor) {
          m = { x: m.x, y: m.y + topOffset, width: m.width, height: m.height - topOffset, geometry_scale: m.geometry_scale, inFullscreen: m.inFullscreen };
        }
      }"""
assert old in s, "anchor not found in dock.js"
s = s.replace(old, new, 1)

old2 = "      this._snapToContainerEdge(this, this.dash, true);"
new2 = """      this._snapToContainerEdge(this, this.dash, true);
      if (vertical && this.extension.panel_mode) {
        this.dash.y = 8;
      }"""
assert old2 in s, "anchor2 not found in dock.js"
s = s.replace(old2, new2, 1)

old3 = """      Main.layoutManager.addChrome(this, {
        affectsStruts: false,
        // affectsInputRegion: false,
        trackFullscreen: true,
      });"""
new3 = """      Main.layoutManager.addChrome(this, {
        affectsStruts: false,
        affectsInputRegion: false,
        trackFullscreen: true,
      });
      Main.layoutManager._trackActor(this.dash, {
        affectsStruts: false,
        affectsInputRegion: true,
        trackFullscreen: false,
      });"""
assert old3 in s, "anchor3 not found in dock.js"
s = s.replace(old3, new3, 1)

old4 = "      Main.layoutManager.removeChrome(this);"
new4 = """      Main.layoutManager._untrackActor(this.dash);
      Main.layoutManager.removeChrome(this);"""
assert old4 in s, "anchor4 not found in dock.js"
s = s.replace(old4, new4, 1)

open(p, "w", encoding="utf-8").write(s)
D2D_PATCH_EOF

# Fix DockBackground y/x coordinates in panel_mode (DockBackground is a child of dock, so relative 0 touches the top bar flush)
python3 - "$EXT_DIR/$D2D_UUID/dockItems.js" << 'D2D_BG_PATCH_EOF'
import sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
old = """        if (panel_mode) {
          if (vertical) {
            this.y = dock.y;
            this.height = dock.height;
          } else {
            this.x = dock.x;
            this.width = dock.width;
          }
        }"""
new = """        if (panel_mode) {
          if (vertical) {
            this.y = 0;
            this.height = dock.height;
          } else {
            this.x = 0;
            this.width = dock.width;
          }
        }"""
assert old in s, "panel_mode anchor not found in dockItems.js"
open(p, "w", encoding="utf-8").write(s.replace(old, new, 1))
D2D_BG_PATCH_EOF

# Stabilize Dock hover tooltip label position (integer rounding + 2px deadband to stop trembling)
python3 - "$EXT_DIR/$D2D_UUID/animator.js" << 'D2D_ANIM_PATCH_EOF'
import sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
old = """          let lsz = icon._label.get_transformed_size();
          if (!isNaN(lsz[0]) && !isNaN(lsz[1])) {
            icon._label.x = tPos[0] + sw / 2 - lsz[0] / 2;
            icon._label.y = tPos[1] + sh / 2 - lsz[1] / 2;
            if (vertical) {
              if (dock._position == DockPosition.LEFT) {
                icon._label.x += sh / 1.5 + icon._label.width / 2;
              } else {
                icon._label.x -= sh / 1.5 + icon._label.width / 2;
              }
              icon._label.y += 2 * (m.geometry_scale || 1);
            } else {
              if (magnify == 0 || dock._iconSize <= 4) {
                sh *= 1.5;
              }
              if (dock._position == DockPosition.BOTTOM) {
                icon._label.y -= sh / 1.25;
              } else {
                icon._label.y += sh / 1.25;
              }
              icon._label.x += 2 * (m.geometry_scale || 1);
            }
          }"""
new = """          let lsz = icon._label.get_transformed_size();
          if (!isNaN(lsz[0]) && !isNaN(lsz[1])) {
            let lx = tPos[0] + sw / 2 - lsz[0] / 2;
            let ly = tPos[1] + sh / 2 - lsz[1] / 2;
            if (vertical) {
              if (dock._position == DockPosition.LEFT) {
                lx += sh / 1.5 + icon._label.width / 2;
              } else {
                lx -= sh / 1.5 + icon._label.width / 2;
              }
              ly += 2 * (m.geometry_scale || 1);
            } else {
              if (magnify == 0 || dock._iconSize <= 4) {
                sh *= 1.5;
              }
              if (dock._position == DockPosition.BOTTOM) {
                ly -= sh / 1.25;
              } else {
                ly += sh / 1.25;
              }
              lx += 2 * (m.geometry_scale || 1);
            }
            lx = Math.round(lx);
            ly = Math.round(ly);
            if (icon._label.opacity === 0 || Math.abs(icon._label.x - lx) > 2 || Math.abs(icon._label.y - ly) > 2) {
              icon._label.x = lx;
              icon._label.y = ly;
            }
          }"""
assert old in s, "label anchor not found in animator.js"
open(p, "w", encoding="utf-8").write(s.replace(old, new, 1))
D2D_ANIM_PATCH_EOF

# ZeravoOS Desktop extension: boot straight to the desktop + Dock + Liquid Glass + Snap Layouts
rm -rf "$EXT_DIR/zeravos-desktop@zeravos.org"
cp -r "$REPO_DIR/config/desktop/gnome/extensions/zeravos-desktop@zeravos.org" "$EXT_DIR/"
chmod -R a+rX "$EXT_DIR/zeravos-desktop@zeravos.org"

# Install extension GSettings schemas globally so Appearance app & dconf can configure them
cp "$EXT_DIR/$D2D_UUID/schemas/"*.gschema.xml "$CHROOT/usr/share/glib-2.0/schemas/" 2>/dev/null || true
cp "$EXT_DIR/$LAMP_UUID/schemas/"*.gschema.xml "$CHROOT/usr/share/glib-2.0/schemas/" 2>/dev/null || true
cp "$EXT_DIR/$CUBE_UUID/schemas/"*.gschema.xml "$CHROOT/usr/share/glib-2.0/schemas/" 2>/dev/null || true
cp "$EXT_DIR/$WOBBLY_UUID/schemas/"*.gschema.xml "$CHROOT/usr/share/glib-2.0/schemas/" 2>/dev/null || true
cp "$EXT_DIR/zeravos-desktop@zeravos.org/schemas/"*.gschema.xml "$CHROOT/usr/share/glib-2.0/schemas/" 2>/dev/null || true
chroot "$CHROOT" glib-compile-schemas /usr/share/glib-2.0/schemas/

# IMPORTANT: GNOME Shell 45+ Extension.getSettings() loads <ext>/schemas/gschemas.compiled whenever the
# schemas/ directory exists. Zips from extensions.gnome.org ship only the .xml, so without compiling here
# the extension crashes on enable (=> no Dock at all on the desktop).
for uuid in "$D2D_UUID" "$LAMP_UUID" "$CUBE_UUID" "$WOBBLY_UUID" "zeravos-desktop@zeravos.org"; do
    chroot "$CHROOT" glib-compile-schemas --strict "/usr/share/gnome-shell/extensions/$uuid/schemas/"
    test -f "$EXT_DIR/$uuid/schemas/gschemas.compiled" || { echo "ERRO: gschemas.compiled ausente em $uuid" >&2; exit 1; }
done
chmod -R a+rX "$EXT_DIR/$D2D_UUID" "$EXT_DIR/$LAMP_UUID" "$EXT_DIR/$CUBE_UUID" "$EXT_DIR/$WOBBLY_UUID" "$EXT_DIR/zeravos-desktop@zeravos.org"

# Shared ZeravoOS i18n module (auto-detects system language for all custom apps)
mkdir -p "$CHROOT/usr/local/lib/zeravos"
cp "$REPO_DIR/config/desktop/common/i18n.py" "$CHROOT/usr/local/lib/zeravos/i18n.py"
chmod 0644 "$CHROOT/usr/local/lib/zeravos/i18n.py"

# ZeravoOS Appearance app (Layouts: macOS / Windows 11 / ZeravoOS Classic, Fonts, Themes, Dock)
cp "$REPO_DIR/config/desktop/appearance/zeravos-appearance.py" "$CHROOT/usr/local/bin/zeravos-appearance"
chmod +x "$CHROOT/usr/local/bin/zeravos-appearance"
cp "$REPO_DIR/config/desktop/appearance/zeravos-appearance.desktop" "$CHROOT/usr/share/applications/zeravos-appearance.desktop"
cp "$REPO_DIR/config/desktop/appearance/zeravos-appearance-handler.desktop" "$CHROOT/usr/share/applications/zeravos-appearance-handler.desktop"

# GNOME Settings Appearance, Apps & Keyboard panel overlays
mkdir -p "$CHROOT/usr/share/zeravos/gcc-overlay/background" "$CHROOT/usr/share/zeravos/gcc-overlay/applications" "$CHROOT/usr/share/zeravos/gcc-overlay/keyboard" "$CHROOT/etc/environment.d" "$CHROOT/etc/skel/.config" "$CHROOT/etc/xdg/autostart"
cp "$REPO_DIR/config/desktop/gnome/gcc-overlay/background/cc-background-panel.ui" \
    "$CHROOT/usr/share/zeravos/gcc-overlay/background/cc-background-panel.ui"
cp "$REPO_DIR/config/desktop/gnome/gcc-overlay/applications/cc-applications-panel.ui" \
    "$CHROOT/usr/share/zeravos/gcc-overlay/applications/cc-applications-panel.ui"
cp "$REPO_DIR/config/desktop/gnome/gcc-overlay/keyboard/cc-keyboard-panel.ui" \
    "$CHROOT/usr/share/zeravos/gcc-overlay/keyboard/cc-keyboard-panel.ui"
chmod 0644 "$CHROOT/usr/share/zeravos/gcc-overlay/background/cc-background-panel.ui" \
    "$CHROOT/usr/share/zeravos/gcc-overlay/applications/cc-applications-panel.ui" \
    "$CHROOT/usr/share/zeravos/gcc-overlay/keyboard/cc-keyboard-panel.ui"
GCC_OVERLAY_VAL="/org/gnome/control-center/background=/usr/share/zeravos/gcc-overlay/background:/org/gnome/control-center/applications=/usr/share/zeravos/gcc-overlay/applications:/org/gnome/control-center/keyboard=/usr/share/zeravos/gcc-overlay/keyboard"
cat > "$CHROOT/etc/environment.d/90-zeravos-gcc.conf" << GCC_ENV_EOF
G_RESOURCE_OVERLAYS=$GCC_OVERLAY_VAL
GCC_ENV_EOF
sed -i '/^G_RESOURCE_OVERLAYS=/d' "$CHROOT/etc/environment" 2>/dev/null || true
echo "G_RESOURCE_OVERLAYS=$GCC_OVERLAY_VAL" >> "$CHROOT/etc/environment"
cat > "$CHROOT/etc/skel/.config/mimeapps.list" << 'MIME_EOF'
[Default Applications]
x-scheme-handler/zeravos-appearance=zeravos-appearance-handler.desktop
x-scheme-handler/zeravos-app-manager=zeravos-app-manager-handler.desktop
x-scheme-handler/zeravos-shortcuts=zeravos-shortcuts-handler.desktop
MIME_EOF
cp "$CHROOT/etc/skel/.config/mimeapps.list" "$CHROOT/etc/xdg/mimeapps.list"

# ZeravoOS Clipboard History (Text & Images) + Autostart Daemon
cp "$REPO_DIR/config/desktop/clipboard/zeravos-clipboard.py" "$CHROOT/usr/local/bin/zeravos-clipboard"
chmod +x "$CHROOT/usr/local/bin/zeravos-clipboard"
cp "$REPO_DIR/config/desktop/clipboard/zeravos-clipboard.desktop" "$CHROOT/usr/share/applications/zeravos-clipboard.desktop"
cp "$REPO_DIR/config/desktop/clipboard/zeravos-clipboard-daemon.desktop" "$CHROOT/etc/xdg/autostart/zeravos-clipboard-daemon.desktop"

# ZeravoOS Keyboard Shortcuts Manager (Windows / macOS / Linux profiles)
cp "$REPO_DIR/config/desktop/shortcuts/zeravos-shortcuts.py" "$CHROOT/usr/local/bin/zeravos-shortcuts"
chmod +x "$CHROOT/usr/local/bin/zeravos-shortcuts"
cp "$REPO_DIR/config/desktop/shortcuts/zeravos-shortcuts-handler.desktop" "$CHROOT/usr/share/applications/zeravos-shortcuts-handler.desktop"

# ZeravoOS Hello (Biometrics, FIDO2 Security Keys & Passkeys)
cp "$REPO_DIR/config/desktop/hello/zeravos-hello.py" "$CHROOT/usr/local/bin/zeravos-hello"
chmod +x "$CHROOT/usr/local/bin/zeravos-hello"
cp "$REPO_DIR/config/desktop/hello/zeravos-hello.desktop" "$CHROOT/usr/share/applications/zeravos-hello.desktop"

# ZeravoOS Security (Antivirus ClamAV/ClamTK + UFW Firewall)
cp "$REPO_DIR/config/desktop/security/zeravos-security.py" "$CHROOT/usr/local/bin/zeravos-security"
chmod +x "$CHROOT/usr/local/bin/zeravos-security"
cp "$REPO_DIR/config/desktop/security/zeravos-security-helper" "$CHROOT/usr/local/bin/zeravos-security-helper"
chmod 0755 "$CHROOT/usr/local/bin/zeravos-security-helper"
cp "$REPO_DIR/config/desktop/security/zeravos-security.desktop" "$CHROOT/usr/share/applications/zeravos-security.desktop"

# ZeravoOS App Updater & System Updater
cp "$REPO_DIR/config/desktop/updater/zeravos-app-updater.py" "$CHROOT/usr/local/bin/zeravos-app-updater"
chmod +x "$CHROOT/usr/local/bin/zeravos-app-updater"
cp "$REPO_DIR/config/desktop/updater/zeravos-app-updater.desktop" "$CHROOT/usr/share/applications/zeravos-app-updater.desktop"
cp "$REPO_DIR/config/desktop/updater/zeravos-app-manager-handler.desktop" "$CHROOT/usr/share/applications/zeravos-app-manager-handler.desktop"

cp "$REPO_DIR/config/desktop/updater/zeravos-system-updater.py" "$CHROOT/usr/local/bin/zeravos-system-updater"
chmod +x "$CHROOT/usr/local/bin/zeravos-system-updater"
cp "$REPO_DIR/config/desktop/updater/zeravos-system-updater.desktop" "$CHROOT/usr/share/applications/zeravos-system-updater.desktop"

# File Explorer (Nautilus): real explorer/folder icon instead of WhiteSur's macOS Finder face.
# /usr/local/share/applications has priority over /usr/share/applications and survives nautilus upgrades.
mkdir -p "$CHROOT/usr/share/icons/hicolor/256x256/apps" "$CHROOT/usr/share/icons/hicolor/scalable/apps" "$CHROOT/usr/local/share/applications"
cp "$REPO_DIR/assets/icons/zeravos-file-explorer.svg" "$CHROOT/usr/share/icons/hicolor/scalable/apps/zeravos-file-explorer.svg"
cp "$REPO_DIR/assets/icons/zeravos-appearance.svg" "$CHROOT/usr/share/icons/hicolor/scalable/apps/zeravos-appearance.svg"
cp "$REPO_DIR/assets/icons/zeravos-hello.svg" "$CHROOT/usr/share/icons/hicolor/scalable/apps/zeravos-hello.svg"
cp "$REPO_DIR/assets/icons/zeravos-security.svg" "$CHROOT/usr/share/icons/hicolor/scalable/apps/zeravos-security.svg"
cp "$REPO_DIR/assets/icons/zeravos-clipboard.png" "$CHROOT/usr/share/icons/hicolor/256x256/apps/zeravos-clipboard.png"
cp "$REPO_DIR/assets/icons/zeravos-app-updater.png" "$CHROOT/usr/share/icons/hicolor/256x256/apps/zeravos-app-updater.png"
cp "$REPO_DIR/assets/icons/zeravos-system-updater.png" "$CHROOT/usr/share/icons/hicolor/256x256/apps/zeravos-system-updater.png"
cp "$REPO_DIR/assets/icons/zeravos-software-properties.png" "$CHROOT/usr/share/icons/hicolor/256x256/apps/zeravos-software-properties.png"
cp "$REPO_DIR/assets/icons/zeravos-software.png" "$CHROOT/usr/share/icons/hicolor/256x256/apps/zeravos-software.png"
rm -f "$CHROOT/usr/share/icons/hicolor/256x256/apps/zeravos-file-explorer.png" \
      "$CHROOT/usr/share/icons/hicolor/256x256/apps/zeravos-appearance.png" \
      "$CHROOT/usr/share/icons/hicolor/scalable/apps/zeravos-software.svg" \
      "$CHROOT/usr/share/icons/hicolor/scalable/apps/zeravos-clipboard.svg" \
      "$CHROOT/usr/share/icons/hicolor/scalable/apps/zeravos-app-updater.svg" \
      "$CHROOT/usr/share/icons/hicolor/scalable/apps/zeravos-system-updater.svg"
sed -e 's/^Icon=.*/Icon=zeravos-file-explorer/' \
    "$CHROOT/usr/share/applications/org.gnome.Nautilus.desktop" > "$CHROOT/usr/local/share/applications/org.gnome.Nautilus.desktop"

# Hide Software & Updates from App Grid while keeping its new icon for system/updates dialogs
if [ -f "$CHROOT/usr/share/applications/software-properties-gtk.desktop" ]; then
    sed -e 's/^Icon=.*/Icon=zeravos-software-properties/' \
        "$CHROOT/usr/share/applications/software-properties-gtk.desktop" > "$CHROOT/usr/local/share/applications/software-properties-gtk.desktop"
    grep -q "^NoDisplay=" "$CHROOT/usr/local/share/applications/software-properties-gtk.desktop" \
        && sed -i 's/^NoDisplay=.*/NoDisplay=true/' "$CHROOT/usr/local/share/applications/software-properties-gtk.desktop" \
        || echo "NoDisplay=true" >> "$CHROOT/usr/local/share/applications/software-properties-gtk.desktop"
fi
# Hide duplicate GNOME Tweaks launcher (all theme, font, window, top bar & touchpad features are unified in ZeravoOS Appearance)
if [ -f "$CHROOT/usr/share/applications/org.gnome.tweaks.desktop" ]; then
    cp "$CHROOT/usr/share/applications/org.gnome.tweaks.desktop" "$CHROOT/usr/local/share/applications/org.gnome.tweaks.desktop"
    grep -q "^NoDisplay=" "$CHROOT/usr/local/share/applications/org.gnome.tweaks.desktop" \
        && sed -i 's/^NoDisplay=.*/NoDisplay=true/' "$CHROOT/usr/local/share/applications/org.gnome.tweaks.desktop" \
        || echo "NoDisplay=true" >> "$CHROOT/usr/local/share/applications/org.gnome.tweaks.desktop"
fi

# Use Zorin OS Software logo for Programas (GNOME Software) everywhere
if [ -f "$CHROOT/usr/share/applications/org.gnome.Software.desktop" ]; then
    sed -e 's/^Icon=.*/Icon=zeravos-software/' \
        "$CHROOT/usr/share/applications/org.gnome.Software.desktop" > "$CHROOT/usr/local/share/applications/org.gnome.Software.desktop"
fi

# Override Files, Software (Zorin logo), and Software & Updates directly inside Papirus & WhiteSur
# icon themes so EVERY surface (Dock, App Grid, GNOME Software -> Installed) uses our exact icons
for pap_dir in "$CHROOT/usr/share/icons/Papirus" "$CHROOT/usr/share/icons/Papirus-Dark" "$CHROOT/usr/share/icons/Papirus-Light"; do
    for sz in 16x16 22x22 24x24 32x32 48x48 64x64; do
        if [ -d "$pap_dir/$sz/apps" ]; then
            for f_name in org.gnome.Nautilus system-file-manager file-manager user-file-manager; do
                rm -f "$pap_dir/$sz/apps/$f_name.svg" "$pap_dir/$sz/apps/$f_name.png"
                cp "$REPO_DIR/assets/icons/zeravos-file-explorer.svg" "$pap_dir/$sz/apps/$f_name.svg"
            done
            for s_name in org.gnome.Software com.gnome.Software gnome-software software-store system-software-install; do
                rm -f "$pap_dir/$sz/apps/$s_name.svg" "$pap_dir/$sz/apps/$s_name.png"
                cp "$REPO_DIR/assets/icons/zeravos-software.png" "$pap_dir/$sz/apps/$s_name.png"
            done
            for sp_name in software-properties cs-software-properties software-properties-gtk; do
                rm -f "$pap_dir/$sz/apps/$sp_name.svg" "$pap_dir/$sz/apps/$sp_name.png"
                cp "$REPO_DIR/assets/icons/zeravos-software-properties.png" "$pap_dir/$sz/apps/$sp_name.png"
            done
        fi
    done
done

for ws_dir in "$CHROOT/usr/share/icons/WhiteSur" "$CHROOT/usr/share/icons/WhiteSur-dark" "$CHROOT/usr/share/icons/WhiteSur-light"; do
    if [ -d "$ws_dir/apps/scalable" ]; then
        for f_name in org.gnome.Nautilus.svg system-file-manager.svg file-manager.svg user-file-manager.svg; do
            rm -f "$ws_dir/apps/scalable/$f_name"
            cp "$REPO_DIR/assets/icons/zeravos-file-explorer.svg" "$ws_dir/apps/scalable/$f_name"
        done
        for s_name in org.gnome.Software com.gnome.Software gnome-software; do
            rm -f "$ws_dir/apps/scalable/$s_name.svg" "$ws_dir/apps/scalable/$s_name.png"
            cp "$REPO_DIR/assets/icons/zeravos-software.png" "$ws_dir/apps/scalable/$s_name.png"
        done
        for sp_name in software-properties.svg cs-software-properties.svg; do
            rm -f "$ws_dir/apps/scalable/$sp_name"
        done
        cp "$REPO_DIR/assets/icons/zeravos-software-properties.png" "$ws_dir/apps/scalable/software-properties.png"
        cp "$REPO_DIR/assets/icons/zeravos-software-properties.png" "$ws_dir/apps/scalable/cs-software-properties.png"
    fi
done

for ic_dir in hicolor Papirus Papirus-Dark Papirus-Light WhiteSur WhiteSur-dark WhiteSur-light; do
    [ -d "$CHROOT/usr/share/icons/$ic_dir" ] && chroot "$CHROOT" gtk-update-icon-cache -f -t "/usr/share/icons/$ic_dir" || true
done
chroot "$CHROOT" update-desktop-database /usr/local/share/applications || true

# Rebrand GNOME Settings "Ubuntu Desktop" panel -> "ZeravoOS Desktop"
# (ubuntu-dock package is already purged, so this panel cannot cause dual docks)
rm -f "$CHROOT/usr/local/share/applications/gnome-ubuntu-panel.desktop"
if [ -f "$CHROOT/usr/share/applications/gnome-ubuntu-panel.desktop" ]; then
    sed -i 's/^Name=.*/Name=ZeravoOS Desktop/' "$CHROOT/usr/share/applications/gnome-ubuntu-panel.desktop"
    sed -i 's/^Comment=.*/Comment=Configurações do ZeravoOS Desktop/' "$CHROOT/usr/share/applications/gnome-ubuntu-panel.desktop"
    sed -i '/^X-Ubuntu-Gettext-Domain=/d' "$CHROOT/usr/share/applications/gnome-ubuntu-panel.desktop"
    sed -i '/^Name\[/d' "$CHROOT/usr/share/applications/gnome-ubuntu-panel.desktop"
fi
for xsf in "$CHROOT/usr/share/xsessions/ubuntu.desktop" "$CHROOT/usr/share/xsessions/ubuntu-xorg.desktop"; do
    if [ -f "$xsf" ]; then
        sed -i 's/^Name=.*/Name=ZeravoOS Desktop/' "$xsf"
    fi
done
chroot "$CHROOT" update-desktop-database /usr/share/applications || true

# Fix GNOME 46 Quick Settings split buttons (real GNOME 46 classes: .quick-menu-toggle & .quick-toggle-arrow)
# Zorin OS-style rounded-rect split button with flat inner edge & 2px gap, keeping existing chevron & sliders
for wt in WhiteSur-Dark WhiteSur-Light; do
    gs_css="$CHROOT/usr/share/themes/$wt/gnome-shell/gnome-shell.css"
    if [ -f "$gs_css" ]; then
        sed -i '/\/\* zeravos-qs-fix \*\//,$d' "$gs_css"
        if [ "$wt" = "WhiteSur-Dark" ]; then
            ARR_BG="rgba(255, 255, 255, 0.06)"
            ARR_HOVER="rgba(255, 255, 255, 0.12)"
            ARR_FG="#ffffff"
        else
            ARR_BG="rgba(0, 0, 0, 0.06)"
            ARR_HOVER="rgba(0, 0, 0, 0.12)"
            ARR_FG="#1f2937"
        fi
        cat >> "$gs_css" << QS_CSS_EOF

/* zeravos-qs-fix */
.quick-settings {
  min-width: 28.5em;
}
.quick-settings-grid {
  spacing-rows: 10px;
  spacing-columns: 10px;
}
.quick-toggle, .quick-menu-toggle, .quick-toggle-has-menu {
  border-radius: 10px;
  min-width: 12.6em;
  max-width: 12.6em;
  min-height: 3.35em;
  border: none;
}
.quick-menu-toggle .quick-toggle,
.quick-toggle-has-menu .quick-toggle {
  min-width: 0;
  max-width: 999px;
}
.quick-menu-toggle .quick-toggle:ltr,
.quick-toggle-has-menu .quick-toggle:ltr {
  border-radius: 10px 0 0 10px;
}
.quick-menu-toggle .quick-toggle:rtl,
.quick-toggle-has-menu .quick-toggle:rtl {
  border-radius: 0 10px 10px 0;
}
.quick-menu-toggle .quick-toggle:ltr:last-child,
.quick-menu-toggle .quick-toggle:rtl:last-child,
.quick-toggle-has-menu .quick-toggle:ltr:last-child,
.quick-toggle-has-menu .quick-toggle:rtl:last-child {
  border-radius: 10px;
}
.quick-menu-toggle .quick-toggle-arrow,
.quick-toggle-has-menu .quick-toggle-menu-button {
  min-width: 2.35em;
  padding: 0 0.72em;
  border: none;
  background-color: $ARR_BG !important;
  color: $ARR_FG;
}
.quick-menu-toggle .quick-toggle-arrow:hover,
.quick-toggle-has-menu .quick-toggle-menu-button:hover {
  background-color: $ARR_HOVER !important;
}
.quick-menu-toggle .quick-toggle-arrow:checked,
.quick-toggle-has-menu .quick-toggle-menu-button:checked {
  background-color: #0860F2 !important;
  color: #ffffff;
}
.quick-menu-toggle .quick-toggle-arrow:checked:hover,
.quick-toggle-has-menu .quick-toggle-menu-button:checked:hover {
  background-color: #1567f1 !important;
  color: #ffffff;
}
.quick-menu-toggle .quick-toggle-arrow:ltr,
.quick-toggle-has-menu .quick-toggle-menu-button:ltr {
  border-radius: 0 10px 10px 0;
  border-left-width: 0;
  margin-left: 2px;
}
.quick-menu-toggle .quick-toggle-arrow:rtl,
.quick-toggle-has-menu .quick-toggle-menu-button:rtl {
  border-radius: 10px 0 0 10px;
  border-right-width: 0;
  margin-right: 2px;
}
QS_CSS_EOF
    fi
done

# Ensure GtkLinkButton pills in GNOME Settings (Desinstalar, Abrir Appearance & Atalhos) look like native theme buttons
for wt in WhiteSur-Dark WhiteSur-Light; do
    if [ "$wt" = "WhiteSur-Dark" ]; then
        NP_BG="rgba(255, 255, 255, 0.12)"
        NP_HOV="rgba(255, 255, 255, 0.20)"
        NP_FG="#f3f4f6"
    else
        NP_BG="rgba(0, 0, 0, 0.08)"
        NP_HOV="rgba(0, 0, 0, 0.14)"
        NP_FG="#111827"
    fi
    for cssf in "$CHROOT/usr/share/themes/$wt/gtk-4.0/gtk.css" "$CHROOT/usr/share/themes/$wt/gtk-4.0/gtk-dark.css"; do
        if [ -f "$cssf" ]; then
            sed -i '/\/\* zeravos-link-pill \*\//,$d' "$cssf"
            cat >> "$cssf" << ZCSS_EOF

/* zeravos-link-pill */
button.link.pill {
    background-color: $NP_BG;
    background-image: none;
    color: $NP_FG;
    border: none;
    border-radius: 9999px;
    padding: 7px 16px;
    font-weight: 600;
    text-decoration: none;
}
button.link.pill:hover {
    background-color: $NP_HOV;
}
button.link.pill label {
    color: $NP_FG;
    text-decoration: none;
}
button.link.pill.destructive-action,
button.link.destructive-action {
    background-color: #e01b24;
    background-image: none;
    color: #ffffff;
    border: none;
    border-radius: 9999px;
    padding: 8px 20px;
    font-weight: 600;
    text-decoration: none;
    box-shadow: 0 2px 6px rgba(224, 27, 36, 0.35);
}
button.link.pill.destructive-action:hover,
button.link.destructive-action:hover {
    background-color: #f66151;
}
button.link.pill.destructive-action label,
button.link.destructive-action label {
    color: #ffffff;
    text-decoration: none;
}
button.link.pill.suggested-action,
button.link.suggested-action {
    background-color: #0a84ff;
    background-image: none;
    color: #ffffff;
    border: none;
    border-radius: 9999px;
    padding: 8px 20px;
    font-weight: 600;
    text-decoration: none;
    box-shadow: 0 2px 6px rgba(10, 132, 255, 0.35);
}
button.link.pill.suggested-action:hover,
button.link.suggested-action:hover {
    background-color: #2593ff;
}
button.link.pill.suggested-action label,
button.link.suggested-action label {
    color: #ffffff;
    text-decoration: none;
}
ZCSS_EOF
        fi
    done
done

# Libadwaita (GTK4) & GTK3 WhiteSur-Dark theme for Nautilus, Settings, Software
mkdir -p "$CHROOT/etc/skel/.config/gtk-4.0" "$CHROOT/etc/skel/.config/gtk-3.0"
cp -r "$CHROOT/usr/share/themes/WhiteSur-Dark/gtk-4.0/"* "$CHROOT/etc/skel/.config/gtk-4.0/"
cp -r "$CHROOT/usr/share/themes/WhiteSur-Dark/gtk-3.0/"* "$CHROOT/etc/skel/.config/gtk-3.0/"
cp "$REPO_DIR/config/desktop/zsh/zshrc" "$CHROOT/etc/skel/.zshrc"

# GNOME dconf system-wide macOS Cupertino defaults
mkdir -p "$CHROOT/etc/dconf/profile" "$CHROOT/etc/dconf/db/local.d"
cp "$REPO_DIR/config/desktop/gnome/user-profile" "$CHROOT/etc/dconf/profile/user"
cp "$REPO_DIR/config/desktop/gnome/00-zeravos-macos" "$CHROOT/etc/dconf/db/local.d/00-zeravos-macos"
chroot "$CHROOT" dconf update

# GDM3 configuration (Xorg + Live autologin for zeravo)
mkdir -p "$CHROOT/etc/gdm3"
cat > "$CHROOT/etc/gdm3/custom.conf" << 'GDM_EOF'
[daemon]
WaylandEnable=false
AutomaticLoginEnable=true
AutomaticLogin=zeravo

[security]

[xdmcp]

[chooser]

[debug]
GDM_EOF

mkdir -p "$CHROOT/var/lib/AccountsService/users"
cat > "$CHROOT/var/lib/AccountsService/users/zeravo" << 'ACC_EOF'
[User]
Session=ubuntu-xorg
XSession=ubuntu-xorg
Icon=/usr/share/pixmaps/zeravos-logo.png
SystemAccount=false
ACC_EOF

# Create live user zeravo (password: zeravo) with /etc/skel configs
chroot "$CHROOT" /bin/bash -e << 'USER_EOF'
if ! id zeravo >/dev/null 2>&1; then
    useradd -m -s /bin/zsh -G sudo,adm,cdrom,dip,plugdev,video,audio,netdev -c "ZeravoOS Live" zeravo
fi
echo "zeravo:zeravo" | chpasswd
echo "zeravo ALL=(ALL) NOPASSWD: ALL" > /etc/sudoers.d/zeravo-live
chmod 0440 /etc/sudoers.d/zeravo-live
cp -r /etc/skel/. /home/zeravo/
chown -R zeravo:zeravo /home/zeravo
USER_EOF

# Calamares Installer Configuration & Branding
mkdir -p "$CHROOT/etc/calamares/branding/zeravos/browsers" "$CHROOT/etc/calamares/modules"
cp "$REPO_DIR/config/calamares/settings.conf" "$CHROOT/etc/calamares/settings.conf"
cp "$REPO_DIR/config/calamares/branding/zeravos/"*.desc "$CHROOT/etc/calamares/branding/zeravos/" 2>/dev/null || true
cp "$REPO_DIR/config/calamares/branding/zeravos/"*.qml "$CHROOT/etc/calamares/branding/zeravos/" 2>/dev/null || true
cp "$REPO_DIR/config/calamares/branding/zeravos/"*.qss "$CHROOT/etc/calamares/branding/zeravos/" 2>/dev/null || true
cp "$REPO_DIR/config/calamares/branding/zeravos/browsers/"*.png "$CHROOT/etc/calamares/branding/zeravos/browsers/"
cp "$REPO_DIR/assets/logo/zeravos-logo.png" "$CHROOT/etc/calamares/branding/zeravos/zeravos-logo.png"
cp "$REPO_DIR/assets/wallpapers/zeravos-cupertino.jpg" "$CHROOT/etc/calamares/branding/zeravos/zeravos-cupertino.jpg"
cp "$REPO_DIR/assets/wallpapers/zeravos-brand.jpg" "$CHROOT/etc/calamares/branding/zeravos/zeravos-brand.jpg"
cp "$REPO_DIR/config/calamares/modules/"*.conf "$CHROOT/etc/calamares/modules/"
cp "$REPO_DIR/config/calamares/zeravos-calamares.sh" "$CHROOT/usr/local/bin/zeravos-calamares"
cp "$REPO_DIR/config/calamares/zeravos-install-browser.sh" "$CHROOT/usr/local/bin/zeravos-install-browser"
chmod +x "$CHROOT/usr/local/bin/zeravos-calamares" "$CHROOT/usr/local/bin/zeravos-install-browser"
if [ -f "$CHROOT/usr/share/applications/calamares.desktop" ]; then
    sed -i 's|^Exec=.*|Exec=/usr/local/bin/zeravos-calamares|' "$CHROOT/usr/share/applications/calamares.desktop"
fi

# OS Branding (ZeravoOS everywhere: Settings About, neofetch, tty, lsb_release)
cat > "$CHROOT/etc/lsb-release" << 'LSB_EOF'
DISTRIB_ID=ZeravoOS
DISTRIB_RELEASE=24.04
DISTRIB_CODENAME=noble
DISTRIB_DESCRIPTION="ZeravoOS 24.04 LTS (macOS Cupertino Edition)"
LSB_EOF

cat > "$CHROOT/usr/lib/os-release" << 'OSREL_EOF'
PRETTY_NAME="ZeravoOS 24.04 LTS (macOS Cupertino Edition)"
NAME="ZeravoOS"
VERSION_ID="24.04"
VERSION="24.04 LTS (Cupertino)"
VERSION_CODENAME=noble
ID=zeravos
ID_LIKE=ubuntu debian
HOME_URL="https://github.com/Pedro21062014/ZeravoOS"
SUPPORT_URL="https://github.com/Pedro21062014/ZeravoOS/issues"
BUG_REPORT_URL="https://github.com/Pedro21062014/ZeravoOS/issues"
UBUNTU_CODENAME=noble
LOGO=zeravos-logo
OSREL_EOF
ln -sf ../usr/lib/os-release "$CHROOT/etc/os-release"

ZERAVOS_VER="${ZERAVOS_VERSION:-$(git -C "$REPO_DIR" describe --tags --abbrev=0 2>/dev/null || echo v2.2.8)}"
cat > "$CHROOT/etc/zeravos-release" << ZREL_EOF
ZERAVOS_NAME="ZeravoOS"
ZERAVOS_VERSION="$ZERAVOS_VER"
ZERAVOS_EDITION="macOS Cupertino Edition"
ZREL_EOF

echo "ZeravoOS 24.04 LTS \n \l" > "$CHROOT/etc/issue"
echo "ZeravoOS 24.04 LTS" > "$CHROOT/etc/issue.net"

# Clean chroot caches before squashing
log "Limpando caches do chroot..."
chroot "$CHROOT" /bin/bash -e << 'CLEAN_EOF'
apt-get autoremove -y
apt-get clean
rm -rf /var/lib/apt/lists/* /tmp/* /var/tmp/*
ln -sf ../run/systemd/resolve/stub-resolv.conf /etc/resolv.conf
CLEAN_EOF

# 5. Prepare ISO directory (kernel, initrd, squashfs, grub)
log "Copiando kernel e initrd para a imagem ISO..."
cp "$CHROOT/boot/vmlinuz-"* "$ISO_DIR/casper/vmlinuz"
cp "$CHROOT/boot/initrd.img-"* "$ISO_DIR/casper/initrd"

log "Gerando filesystem.manifest e filesystem.size..."
chroot "$CHROOT" dpkg-query -W --showformat='${Package} ${Version}\n' > "$ISO_DIR/casper/filesystem.manifest"
printf $(du -sx --block-size=1 "$CHROOT" | cut -f1) > "$ISO_DIR/casper/filesystem.size"

# Unmount virtual filesystems before mksquashfs
cleanup

log "Compactando sistema de arquivos com mksquashfs (zstd)..."
rm -f "$ISO_DIR/casper/filesystem.squashfs"
mksquashfs "$CHROOT" "$ISO_DIR/casper/filesystem.squashfs" -comp zstd -Xcompression-level 15 -noappend -e boot

# GRUB config
cp "$REPO_DIR/config/grub/grub.cfg" "$ISO_DIR/boot/grub/grub.cfg"

# Disk metadata
mkdir -p "$ISO_DIR/.disk"
echo "ZeravoOS 24.04 LTS (macOS Cupertino Edition - GNOME 46) - amd64" > "$ISO_DIR/.disk/info"
touch "$ISO_DIR/.disk/base_installable"
echo "full_cd/single" > "$ISO_DIR/.disk/cd_type"

# 6. Build Hybrid Bootable ISO (BIOS + UEFI)
log "Gerando ISO híbrida bootável em $OUT_ISO..."
rm -f "$OUT_ISO"
grub-mkrescue -o "$OUT_ISO" "$ISO_DIR" -- -volid "ZERAVOOS"

log "Build concluído com sucesso!"
ls -lh "$OUT_ISO"
