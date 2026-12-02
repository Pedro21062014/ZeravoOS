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
    gnome-shell-extension-ubuntu-dock \
    gnome-shell-extension-appindicator \
    xdg-desktop-portal-gnome \
    xdg-desktop-portal-gtk \
    xdg-user-dirs \
    xdg-utils \
    dconf-cli \
    dbus-x11 \
    python3-gi \
    gir1.2-gtk-4.0 \
    gir1.2-adw-1 \
    pulseaudio \
    gvfs \
    gvfs-backends \
    gtk2-engines-murrine \
    fonts-inter \
    fonts-jetbrains-mono \
    fonts-noto-color-emoji \
    plymouth \
    plymouth-themes \
    yaru-theme-icon \
    adwaita-icon-theme

# Remove XFCE/LightDM/Plank if upgrading an existing chroot
apt-get purge -y lightdm lightdm-gtk-greeter plank xfce4 xfce4-panel xfdesktop4 xfwm4 2>/dev/null || true

# Apps + Calamares Installer
apt-get install -y --no-install-recommends \
    calamares \
    calamares-settings-ubuntu-common \
    vlc \
    timeshift \
    gnome-software \
    gnome-software-plugin-flatpak \
    flatpak \
    htop \
    neofetch \
    zsh \
    git \
    nano \
    unzip

# Remove Firefox if present and install Brave Browser
apt-get purge -y firefox firefox-l10n-pt-br 2>/dev/null || true
rm -f /etc/apt/sources.list.d/mozilla.list /etc/apt/preferences.d/mozilla
curl -fsSLo /usr/share/keyrings/brave-browser-archive-keyring.gpg https://brave-browser-apt-release.s3.brave.com/brave-browser-archive-keyring.gpg
echo "deb [signed-by=/usr/share/keyrings/brave-browser-archive-keyring.gpg] https://brave-browser-apt-release.s3.brave.com/ stable main" > /etc/apt/sources.list.d/brave-browser-release.list
apt-get update
apt-get install -y --no-install-recommends brave-browser

# Enable services
systemctl enable NetworkManager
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
mkdir -p "$CHROOT/usr/share/backgrounds/zeravos" "$CHROOT/usr/share/pixmaps" "$CHROOT/usr/share/gnome-background-properties"
cp "$REPO_DIR/assets/wallpapers/"*.jpg "$CHROOT/usr/share/backgrounds/zeravos/"
cp "$REPO_DIR/config/desktop/gnome/zeravos-wallpapers.xml" "$CHROOT/usr/share/gnome-background-properties/zeravos-wallpapers.xml"
cp "$REPO_DIR/assets/logo/"*.png "$CHROOT/usr/share/pixmaps/"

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

# Dock hover magnification & glow effect
for t in WhiteSur-Dark WhiteSur-Light; do
    if [ -f "$CHROOT/usr/share/themes/$t/gnome-shell/gnome-shell.css" ]; then
        cat "$REPO_DIR/config/desktop/gnome/dock-hover.css" >> "$CHROOT/usr/share/themes/$t/gnome-shell/gnome-shell.css"
    fi
done

# ZeravoOS Appearance app (Layouts: macOS / Windows 11 / Ubuntu, Fonts, Themes, Dock)
cp "$REPO_DIR/config/desktop/appearance/zeravos-appearance.py" "$CHROOT/usr/local/bin/zeravos-appearance"
chmod +x "$CHROOT/usr/local/bin/zeravos-appearance"
cp "$REPO_DIR/config/desktop/appearance/zeravos-appearance.desktop" "$CHROOT/usr/share/applications/zeravos-appearance.desktop"
chroot "$CHROOT" update-desktop-database /usr/share/applications || true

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
mkdir -p "$CHROOT/etc/calamares/branding/zeravos" "$CHROOT/etc/calamares/modules"
cp "$REPO_DIR/config/calamares/settings.conf" "$CHROOT/etc/calamares/settings.conf"
cp "$REPO_DIR/config/calamares/branding/zeravos/"* "$CHROOT/etc/calamares/branding/zeravos/"
cp "$REPO_DIR/assets/logo/zeravos-logo.png" "$CHROOT/etc/calamares/branding/zeravos/zeravos-logo.png"
cp "$REPO_DIR/config/calamares/modules/"*.conf "$CHROOT/etc/calamares/modules/"

# OS Branding
cat > "$CHROOT/etc/lsb-release" << 'LSB_EOF'
DISTRIB_ID=ZeravoOS
DISTRIB_RELEASE=24.04
DISTRIB_CODENAME=noble
DISTRIB_DESCRIPTION="ZeravoOS 24.04 LTS (macOS Cupertino Edition)"
LSB_EOF

# Clean chroot caches before squashing
log "Limpando caches do chroot..."
chroot "$CHROOT" /bin/bash -e << 'CLEAN_EOF'
apt-get autoremove -y
apt-get clean
rm -rf /var/lib/apt/lists/* /tmp/* /var/tmp/*
rm -f /etc/resolv.conf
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
