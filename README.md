# ZeravoOS 24.04 LTS — Liquid Glass Edition

> **Bilingual Documentation:** [English](#english) • [Português](#português)

![ZeravoOS Banner](assets/wallpapers/zeravos-brand.jpg)

---

<a name="english"></a>
## 🇺🇸 English

**ZeravoOS** is a Linux distribution based on **Ubuntu 24.04 LTS (Noble Numbat)** crafted with a **macOS Cupertino & Liquid Glass-inspired desktop**, shipped as a **live** (`casper`) image with persistence support, **adaptive Dark/Light Calamares graphical installer**, and hybrid **BIOS + UEFI** boot.

### ✨ Highlights
- **Real-Time Liquid Glass Engine (GLSL)**: Apple-style optical edge refraction, prismatic dispersion, Fresnel specular rim highlights, and crystal-clear center across the **Dock**, **Quick Settings**, **Calendar/Notifications**, **context menus**, **Dock window previews**, and **Snap Layouts** — with live transparency control (10%–95%) and Dark/Light mode adaptation.
- **macOS Global Menu Bar**: Top panel menu bar (`Z | Active App | File | Edit | View | Window | Help`) enabled by default in the macOS layout and toggleable anytime in **Appearance**.
- **Windows / Zorin-Style Start Menu**: Categorized two-column Start Menu anchored directly above the Apps button with dynamic categories (appearing automatically as you install apps), live search, user profile, personal folders, system shortcuts, and power bar.
- **GNOME 46 Cupertino Desktop**: **WhiteSur-Dark** & **WhiteSur-Light** themes (GTK3 + Libadwaita GTK4 + GNOME Shell) with **Papirus** icon pack, Zorin Software logo, and left traffic-light window controls (`close,minimize,maximize:`).
- **Floating macOS Dock (`dash2dock-lite`)**: Centered bottom dock with magnification & rise animations, Magic Lamp minimize effect, and hover window previews.
- **Unified ZeravoOS `Appearance` App**: All-in-one GTK4/Libadwaita customizer to switch between **macOS Cupertino**, **Windows 11**, and **ZeravoOS Classic** layouts, Dark/Light mode, **Liquid Glass** toggle + transparency slider, Start Menu vs. Full-Screen Grid, Global Menu Bar, advanced themes (icons, cursor, GTK, Shell, sound), fonts, window titlebars, top bar/clock, and touchpad options.
- **Audio, Bluetooth & Included Apps**: Full **PipeWire + WirePlumber** Bluetooth audio stack, **Brave Browser**, **GNOME Files (Nautilus)**, **GNOME Terminal** (`zsh` + `neofetch`), **VLC**, **GNOME Software** (Flatpak), **ZeravoOS Clipboard**, **ZeravoOS Hello**, **App/System Updaters**, **Camera**, **Disks**, **Calculator**, **Text Editor**, and **Timeshift**.

### 🖥️ Interface & Screenshots

#### macOS Cupertino Layout, Global Menu Bar & Liquid Glass
![macOS Menu Bar & Liquid Glass](screenshots/macos_menubar_liquid_glass.png)

#### Liquid Glass — Quick Settings (Dark & Light Mode)
| Dark Mode | Light Mode |
|---|---|
| ![Quick Settings Dark](screenshots/liquid_glass_quick_settings.png) | ![Quick Settings Light](screenshots/liquid_glass_light_mode.png) |

#### Liquid Glass — Calendar & Notifications
![Calendar & Notifications Liquid Glass](screenshots/liquid_glass_calendar.png)

#### Windows / Zorin-Style Start Menu (Dynamic Categories + Papirus Icons)
| Dark Mode | Light Mode |
|---|---|
| ![Start Menu Dark](screenshots/windows_start_menu_dark.png) | ![Start Menu Light](screenshots/windows_start_menu_light.png) |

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

O **ZeravoOS** é uma distribuição Linux baseada no **Ubuntu 24.04 LTS (Noble Numbat)** criada com um **desktop inspirado no macOS Cupertino com Liquid Glass**, distribuída como imagem **live** (`casper`) com suporte a persistência, **instalador gráfico Calamares adaptável ao tema Claro/Escuro** e boot híbrido **BIOS + UEFI**.

### ✨ Destaques
- **Motor Liquid Glass em Tempo Real (GLSL)**: refração óptica convexa nas bordas, dispersão cromática prismática, realce especular Fresnel e centro cristalino no **Dock**, **Configurações Rápidas**, **Calendário/Notificações**, **menus de contexto**, **previews de janelas** e **Snap Layouts** — com controle de transparência ao vivo (10%–95%) e adaptação automática ao Modo Escuro/Claro.
- **Barra de Menus Global estilo macOS**: barra superior com `Z | App Ativo | Arquivo | Editar | Visualizar | Janela | Ajuda`, ativada por padrão no layout macOS e alternável a qualquer momento no app **Aparência**.
- **Menu Iniciar estilo Windows / Zorin OS**: menu em duas colunas ancorado diretamente acima do botão de aplicativos, com **categorias dinâmicas** (que surgem automaticamente conforme você instala novos apps), busca em tempo real, avatar do usuário, pastas pessoais, atalhos do sistema e barra de energia.
- **Desktop GNOME 46 Cupertino**: temas **WhiteSur-Dark** & **WhiteSur-Light** (GTK3 + Libadwaita GTK4 + GNOME Shell) com pacote de ícones **Papirus**, logo do Programas estilo Zorin OS e botões semáforo à esquerda (`close,minimize,maximize:`).
- **Dock Flutuante estilo macOS (`dash2dock-lite`)**: dock inferior centralizado com zoom e elevação ao passar o mouse, efeito Magic Lamp ao minimizar e previews de janelas.
- **App ZeravoOS `Aparência` Unificado**: central completa em GTK4/Libadwaita para alternar entre os layouts **macOS Cupertino**, **Windows 11** e **ZeravoOS Classic**, Modo Escuro/Claro, **Liquid Glass** (`Preview`) + nível de transparência, estilo do Menu de Aplicativos, Barra de Menus macOS, temas avançados (ícones, cursor, GTK, Shell, som), fontes, barra de título das janelas, barra superior/relógio e touchpad.
- **Áudio, Bluetooth e Aplicativos Incluídos**: stack completo **PipeWire + WirePlumber** com áudio Bluetooth estável, **Brave Browser**, **Arquivos (Nautilus)**, **Terminal** (`zsh` + `neofetch`), **VLC**, **Programas (GNOME Software / Flatpak)**, **Área de Transferência**, **ZeravoOS Hello**, **Atualizadores**, **Câmera**, **Discos**, **Calculadora**, **Editor de Texto** e **Timeshift**.

### 🖥️ Interface & Capturas de Tela

#### Layout macOS Cupertino, Barra de Menus Global & Liquid Glass
![Barra de Menus macOS e Liquid Glass](screenshots/macos_menubar_liquid_glass.png)

#### Liquid Glass — Configurações Rápidas (Modo Escuro & Claro)
| Modo Escuro | Modo Claro |
|---|---|
| ![Configurações Rápidas Escuro](screenshots/liquid_glass_quick_settings.png) | ![Configurações Rápidas Claro](screenshots/liquid_glass_light_mode.png) |

#### Liquid Glass — Calendário & Notificações
![Calendário e Notificações Liquid Glass](screenshots/liquid_glass_calendar.png)

#### Menu Iniciar estilo Windows / Zorin OS (Categorias Dinâmicas + Ícones Papirus)
| Modo Escuro | Modo Claro |
|---|---|
| ![Menu Iniciar Escuro](screenshots/windows_start_menu_dark.png) | ![Menu Iniciar Claro](screenshots/windows_start_menu_light.png) |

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
