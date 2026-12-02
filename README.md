# ZeravoOS 24.04 LTS — macOS Cupertino Edition

> **Bilingual Documentation:** [English](#english) • [Interface Showcase](#interface--screenshots--capturas-da-interface) • [Português](#português)

![ZeravoOS Banner](assets/wallpapers/zeravos-brand.jpg)

---

<a name="english"></a>
## 🇺🇸 English

**ZeravoOS** is a Linux distribution based on **Ubuntu 24.04 LTS (Noble Numbat)** crafted with a **macOS Sonoma/Sequoia-inspired desktop**, shipped as a **live** (`casper`) image with persistence support, **Calamares graphical installer**, and hybrid **BIOS + UEFI** boot.

### ✨ Highlights
- **GNOME 46 Cupertino Desktop**: **WhiteSur-Dark** & **WhiteSur-Light** themes (GTK3 + Libadwaita GTK4 + GNOME Shell) with left traffic-light window controls (`close,minimize,maximize:`).
- **Floating macOS Dock**: Centered bottom dock (`ubuntu-dock`) with hover glow/lift effect, pinned **Finder (Nautilus 46)**, **Brave Browser**, **GNOME Terminal**, **VLC**, **App Store**, **Appearance**, **Calamares**, **Trash**, and **Launchpad**.
- **ZeravoOS `Appearance` App**: Built-in GTK4/Libadwaita app to switch live between **macOS**, **Windows 11**, and **Ubuntu** layouts, Dark/Light mode, fonts, text scaling, dock size/opacity, animations, and wallpapers.
- **Custom Boot & Installer**: Minimalist black **Plymouth** splash with the official white **Z** logo, and **Calamares** graphical installer.
- **Included Apps**: **Brave Browser** (official `.deb` repo), **GNOME Files (Nautilus)**, **GNOME Terminal** (`zsh` + `neofetch`), **VLC**, **GNOME Software** (Flatpak support), **Timeshift**, and **htop**.

### 🔑 Default Live Session Credentials
- **Username**: `zeravo`
- **Password**: `zeravo`

---

<a name="interface--screenshots--capturas-da-interface"></a>
## 🖥️ Interface & Screenshots / Capturas da Interface

### Desktop, Dock Hover Effect & `Appearance` App
![ZeravoOS Dock Hover](screenshots/gnome_dock_hover.png)

### GNOME Files (Finder) & Terminal (`zsh` + `neofetch`)
![ZeravoOS Finder and Terminal](screenshots/gnome_terminal_open.png)

### Plymouth Boot Splash (White Z Logo)
![ZeravoOS Boot Splash](screenshots/zeravos_boot_white_z.png)

### Included Wallpapers / Papéis de Parede Incluídos

| Cupertino Waves (Default) | ZeravoOS Brand | Cristo Redentor (Rio) |
|---|---|---|
| ![Cupertino Waves](assets/wallpapers/zeravos-cupertino.jpg) | ![ZeravoOS Brand](assets/wallpapers/zeravos-brand.jpg) | ![Cristo Redentor](assets/wallpapers/zeravos-cristo-redentor.jpg) |

| Cataratas do Iguaçu | Lençóis Maranhenses | Cupertino Peaks |
|---|---|---|
| ![Cataratas do Iguaçu](assets/wallpapers/zeravos-cataratas-iguacu.jpg) | ![Lençóis Maranhenses](assets/wallpapers/zeravos-lencois-maranhenses.jpg) | ![Cupertino Peaks](assets/wallpapers/zeravos-peaks.jpg) |

---

<a name="português"></a>
## 🇧🇷 Português

O **ZeravoOS 24.04 LTS** é uma distribuição Linux baseada no **Ubuntu 24.04 LTS (Noble)** com visual inspirado no **macOS**, pronta para uso **Live** (`casper`) com persistência e **instalável** via **Calamares**, com boot híbrido **BIOS e UEFI**.

### Conteúdo e Visual do Sistema

| Item | Configuração |
|------|--------------|
| Base | Ubuntu 24.04 LTS (`noble`), `amd64` / `x86_64` |
| Desktop | **GNOME 46** (Cupertino Edition) + Dock flutuante (`ubuntu-dock`) |
| Tema Global | **WhiteSur-Dark** / **WhiteSur-Light** (GTK3 + Libadwaita GTK4 + GNOME Shell, botões à esquerda) |
| Ícones e Cursores | **WhiteSur Icon Theme** + **WhiteSur Cursors** |
| Explorador de Arquivos | **GNOME Files (Nautilus 46)** com Libadwaita WhiteSur-Dark e pastas macOS |
| Personalização | App nativo **`Appearance`** (Layouts **macOS**, **Windows 11**, **Ubuntu**, Fontes, Tema, Dock) |
| Navegador | **Brave Browser** (repositório oficial) |
| Wallpapers | 6 papéis de parede em alta resolução (Cupertino, ZeravoOS Logo, Cristo Redentor, Cataratas do Iguaçu, Lençóis Maranhenses e Montanhas) |
| Tela de Login | **GDM3** com autologin na sessão Live (`zeravo` / `zeravo`) |
| Boot Splash | **Plymouth** minimalista preto com o logo **Z** branco oficial |
| Instalador | **Calamares** (instalador gráfico com particionamento guiado) |
| Compressão | **zstd** (`mksquashfs`) |
| Idioma e Fuso | `pt_BR.UTF-8` • `America/Sao_Paulo` |
| Persistência | **Sim** (`persistent` via `casper-rw`) |
| Shell | **Zsh** + `neofetch` |

### Como construir a ISO localmente / Build Locally

```bash
sudo apt-get update
sudo apt-get install -y debootstrap squashfs-tools xorriso grub-pc-bin grub-efi-amd64-bin grub-common mtools dosfstools curl wget git
sudo bash build.sh
```

A ISO final será gerada em `dist/ZeravoOS-24.04-amd64.iso`.  
Também há um workflow automático em [`.github/workflows/build-iso.yml`](.github/workflows/build-iso.yml) para gerar e publicar a ISO diretamente nas **Releases** do GitHub.

### Como gravar num pendrive e bootar / Flashing to USB

```bash
sudo dd if=ZeravoOS-24.04-amd64.iso of=/dev/sdX bs=4M status=progress
sync
```

> Ou use **Rufus** (modo *Write* / *DD*) ou **balenaEtcher**.  
> No menu GRUB, escolha **"ZeravoOS 24.04 LTS - Iniciar Live (macOS Cupertino Edition)"**.
