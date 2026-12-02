# ZeravoOS 24.04 LTS — macOS Cupertino Edition

> **Bilingual Documentation:** [English](#english) • [Português](#português)

![ZeravoOS Banner](assets/wallpapers/zeravos-brand.jpg)

---

<a name="english"></a>
## 🇺🇸 English

**ZeravoOS** is a Linux distribution based on **Ubuntu 24.04 LTS (Noble Numbat)** crafted with a **macOS Sonoma/Sequoia-inspired desktop**, shipped as a **live** (`casper`) image with persistence support, **Calamares graphical installer**, and hybrid **BIOS + UEFI** boot.

### ✨ Highlights
- **GNOME 46 Cupertino Desktop**: **WhiteSur-Dark** & **WhiteSur-Light** themes (GTK3 + Libadwaita GTK4 + GNOME Shell) with left traffic-light window controls (`close,minimize,maximize:`).
- **Floating macOS Dock**: Centered bottom dock (`ubuntu-dock`) with hover glow/lift effect, pinned **Finder (Nautilus 46)**, **Brave Browser**, **GNOME Terminal**, **VLC**, **App Store**, **Appearance**, **Calamares**, **Trash**, and **Launchpad**.
- **ZeravoOS `Appearance` App**: Built-in GTK4/Libadwaita app to switch live between **macOS**, **Windows 11**, and **Ubuntu** layouts, Dark/Light mode, fonts, text scaling, dock size/opacity, animations, and 6 wallpapers.
- **Custom Boot & Installer**: Minimalist black **Plymouth** splash with the official white **Z** logo, and **Calamares** graphical installer.
- **Included Apps**: **Brave Browser** (official `.deb` repo), **GNOME Files (Nautilus)**, **GNOME Terminal** (`zsh` + `neofetch`), **VLC**, **GNOME Software** (Flatpak support), **Timeshift**, and **htop**.

### 🖥️ Interface & Screenshots

#### Desktop, Dock Hover Effect & `Appearance` App
![ZeravoOS Dock Hover](screenshots/gnome_dock_hover.png)

#### GNOME Files (Finder) & Terminal (`zsh` + `neofetch`)
![ZeravoOS Finder and Terminal](screenshots/gnome_terminal_open.png)

#### Plymouth Boot Splash (White Z Logo)
![ZeravoOS Boot Splash](screenshots/zeravos_boot_white_z.png)

#### Included Wallpapers

| Cupertino Waves (Default) | ZeravoOS Brand | Cristo Redentor (Rio) |
|---|---|---|
| ![Cupertino Waves](assets/wallpapers/zeravos-cupertino.jpg) | ![ZeravoOS Brand](assets/wallpapers/zeravos-brand.jpg) | ![Cristo Redentor](assets/wallpapers/zeravos-cristo-redentor.jpg) |

| Cataratas do Iguaçu | Lençóis Maranhenses | Cupertino Peaks |
|---|---|---|
| ![Cataratas do Iguaçu](assets/wallpapers/zeravos-cataratas-iguacu.jpg) | ![Lençóis Maranhenses](assets/wallpapers/zeravos-lencois-maranhenses.jpg) | ![Cupertino Peaks](assets/wallpapers/zeravos-peaks.jpg) |

### 🔑 Default Live Session Credentials
- **Username**: `zeravo`
- **Password**: `zeravo`

### 📦 How to Build & Flash
```bash
sudo apt-get update
sudo apt-get install -y debootstrap squashfs-tools xorriso grub-pc-bin grub-efi-amd64-bin grub-common mtools dosfstools curl wget git
sudo bash build.sh
```
The ISO is generated at `dist/ZeravoOS-24.04-amd64.iso` (also built automatically via [`.github/workflows/build-iso.yml`](.github/workflows/build-iso.yml)).  
To flash onto a USB drive:
```bash
sudo dd if=dist/ZeravoOS-24.04-amd64.iso of=/dev/sdX bs=4M status=progress
sync
```
> Or use **Rufus** (*Write* / *DD* mode) or **balenaEtcher**. In the GRUB menu, choose **"ZeravoOS 24.04 LTS - Iniciar Live (macOS Cupertino Edition)"**.

---

<a name="português"></a>
## 🇧🇷 Português

O **ZeravoOS** é uma distribuição Linux baseada no **Ubuntu 24.04 LTS (Noble Numbat)** criada com um **desktop inspirado no macOS Sonoma/Sequoia**, distribuída como imagem **live** (`casper`) com suporte a persistência, **instalador gráfico Calamares** e boot híbrido **BIOS + UEFI**.

### ✨ Destaques
- **Desktop GNOME 46 Cupertino**: temas **WhiteSur-Dark** & **WhiteSur-Light** (GTK3 + Libadwaita GTK4 + GNOME Shell) com botões semáforo à esquerda (`close,minimize,maximize:`).
- **Dock Flutuante estilo macOS**: dock inferior centralizado (`ubuntu-dock`) com efeito visual de brilho/elevação ao passar o mouse, com **Finder (Nautilus 46)**, **Brave Browser**, **GNOME Terminal**, **VLC**, **App Store**, **Appearance**, **Calamares**, **Lixeira** e **Launchpad** fixados.
- **App ZeravoOS `Appearance`**: aplicativo nativo em GTK4/Libadwaita para alternar ao vivo entre os layouts **macOS**, **Windows 11** e **Ubuntu**, modo Escuro/Claro, fontes, escala de texto, tamanho/opacidade do Dock, animações e 6 papéis de parede.
- **Boot e Instalador Personalizados**: tela de boot **Plymouth** minimalista preta com o logo **Z** branco oficial e instalador gráfico **Calamares**.
- **Aplicativos Incluídos**: **Brave Browser** (repositório `.deb` oficial), **GNOME Files (Nautilus)**, **GNOME Terminal** (`zsh` + `neofetch`), **VLC**, **GNOME Software** (suporte Flatpak), **Timeshift** e **htop**.

### 🖥️ Interface & Capturas de Tela

#### Desktop, Efeito Hover no Dock & App `Appearance`
![ZeravoOS Dock Hover](screenshots/gnome_dock_hover.png)

#### GNOME Files (Finder) & Terminal (`zsh` + `neofetch`)
![ZeravoOS Finder e Terminal](screenshots/gnome_terminal_open.png)

#### Plymouth Boot Splash (Logo Z Branco)
![ZeravoOS Boot Splash](screenshots/zeravos_boot_white_z.png)

#### Papéis de Parede Incluídos

| Cupertino Waves (Padrão) | ZeravoOS Brand | Cristo Redentor (Rio) |
|---|---|---|
| ![Cupertino Waves](assets/wallpapers/zeravos-cupertino.jpg) | ![ZeravoOS Brand](assets/wallpapers/zeravos-brand.jpg) | ![Cristo Redentor](assets/wallpapers/zeravos-cristo-redentor.jpg) |

| Cataratas do Iguaçu | Lençóis Maranhenses | Cupertino Peaks |
|---|---|---|
| ![Cataratas do Iguaçu](assets/wallpapers/zeravos-cataratas-iguacu.jpg) | ![Lençóis Maranhenses](assets/wallpapers/zeravos-lencois-maranhenses.jpg) | ![Cupertino Peaks](assets/wallpapers/zeravos-peaks.jpg) |

### 🔑 Credenciais da Sessão Live
- **Usuário**: `zeravo`
- **Senha**: `zeravo`

### 📦 Como Construir e Gravar a ISO
```bash
sudo apt-get update
sudo apt-get install -y debootstrap squashfs-tools xorriso grub-pc-bin grub-efi-amd64-bin grub-common mtools dosfstools curl wget git
sudo bash build.sh
```
A ISO é gerada em `dist/ZeravoOS-24.04-amd64.iso` (também construída automaticamente via [`.github/workflows/build-iso.yml`](.github/workflows/build-iso.yml)).  
Para gravar em um pendrive:
```bash
sudo dd if=dist/ZeravoOS-24.04-amd64.iso of=/dev/sdX bs=4M status=progress
sync
```
> Ou use **Rufus** (modo *Write* / *DD*) ou **balenaEtcher**. No menu GRUB, escolha **"ZeravoOS 24.04 LTS - Iniciar Live (macOS Cupertino Edition)"**.
