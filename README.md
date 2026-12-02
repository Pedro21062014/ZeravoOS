# ZeravoOS 24.04 LTS (macOS Cupertino Edition)

Sistema **ZeravoOS** — uma distribuição Linux baseada em **Ubuntu 24.04 LTS (Noble)** com visual inspirado no **macOS Sonoma/Sequoia**, construída como imagem **live** (`casper`) e **instalável** via **Calamares**, com boot híbrido **BIOS e UEFI**.

---

## Conteúdo e Visual do Sistema

| Item | Configuração |
|------|--------------|
| Base | Ubuntu 24.04 LTS (`noble`), `amd64` / `x86_64` |
| Desktop | **GNOME 46** (Cupertino Edition) + Floating macOS Dock (`ubuntu-dock`) |
| Tema Global | **WhiteSur-Dark** / **WhiteSur-Light** (GTK3 + Libadwaita GTK4 + GNOME Shell, botões à esquerda) |
| Ícones e Cursores | **WhiteSur Icon Theme** + **WhiteSur Cursors** |
| Explorador de Arquivos | **GNOME Files (Nautilus 46)** com Libadwaita WhiteSur-Dark e pastas macOS |
| Dock Inferior | Flutuante centralizado (`BOTTOM`, `dash-to-dock`, sem lacunas) com Lixeira e Launchpad |
| Wallpapers | 2 papéis de parede personalizados em alta resolução (`zeravos-cupertino.jpg`, `zeravos-peaks.jpg`) |
| Tela de Login | **GDM3** com autologin na sessão Live (`zeravo` / `zeravo`) |
| Boot Splash | **Plymouth** minimalista com logo ZeravoOS e barra de progresso |
| Instalador | **Calamares** (instalador gráfico com particionamento guiado) |
| Compressão | **zstd** (`mksquashfs`) |
| Idioma e Fuso | `pt_BR.UTF-8` • `America/Sao_Paulo` |
| Persistência | **Sim** (`persistent` via `casper-rw`) |
| Shell | **Zsh** + `neofetch` |

### Aplicativos incluídos
- **Brave** (navegador oficial via repositório Brave)
- **GNOME Files / Nautilus** (Finder)
- **Spotlight** (`Super + Espaço` via Rofi)
- **Terminal** (XFCE Terminal translúcido escuro com `JetBrains Mono`)
- **VLC**
- **Central de Apps** (GNOME Software + suporte Flatpak)
- **Timeshift**
- **htop** & **neofetch**
- **Calamares** (Instalador do sistema)

---

## Como construir a ISO localmente

```bash
sudo apt-get update
sudo apt-get install -y debootstrap squashfs-tools xorriso grub-pc-bin grub-efi-amd64-bin grub-common mtools dosfstools curl wget git
sudo bash build.sh
```

A ISO final será gerada em `dist/ZeravoOS-24.04-amd64.iso`.

Também há um workflow automático em [`.github/workflows/build-iso.yml`](.github/workflows/build-iso.yml) para gerar a ISO via GitHub Actions.

---

## Como gravar e bootar

```bash
sudo dd if=dist/ZeravoOS-24.04-amd64.iso of=/dev/sdX bs=4M status=progress
sync
```

> Ou use **Rufus** (modo *Write* / *DD*) ou **balenaEtcher**.
> No menu GRUB, escolha **"ZeravoOS 24.04 LTS — Iniciar Live (macOS Cupertino Edition)"**.
