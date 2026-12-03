#!/usr/bin/env python3
"""
ZeravoOS System Updater — Busca novas versões oficiais do ZeravoOS nas Releases do GitHub,
baixa e aplica as atualizações do sistema + pacotes base e permite reiniciar.
"""
import json
import os
import re
import shutil
import subprocess
import tarfile
import tempfile
import threading
import urllib.request
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib

GITHUB_REPO = "Pedro21062014/ZeravoOS"
GITHUB_LATEST_API = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"


def read_local_version():
    for p in ("/etc/zeravos-release", "/etc/os-release"):
        if os.path.exists(p):
            try:
                txt = open(p, encoding="utf-8").read()
                for line in txt.splitlines():
                    if line.startswith("ZERAVOS_VERSION="):
                        return line.split("=", 1)[1].strip().strip('"')
            except Exception:
                pass
    return "v2.2.0"


def parse_semver(tag):
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", str(tag or ""))
    if m:
        return (int(m.group(1)), int(m.group(2)), int(m.group(3)))
    return (0, 0, 0)


def is_newer_release(remote_tag, local_ver):
    if not remote_tag:
        return False
    return parse_semver(remote_tag) > parse_semver(local_ver)


def run_privileged(cmd_list):
    if os.geteuid() == 0:
        return cmd_list
    test = subprocess.run(["sudo", "-n", "true"], capture_output=True)
    if test.returncode == 0:
        return ["sudo", "-n"] + cmd_list
    if shutil.which("pkexec"):
        return ["pkexec"] + cmd_list
    return ["sudo"] + cmd_list


class SystemUpdaterWindow(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Atualização do Sistema ZeravoOS")
        self.set_icon_name("zeravos-system-updater")
        self.set_default_size(680, 560)
        self.busy = False
        self.sys_updates = []
        self.local_ver = read_local_version()
        self.latest_tag = None
        self.latest_title = ""
        self.latest_notes = ""
        self.tarball_url = None
        self.has_release_update = False

        self.toast_overlay = Adw.ToastOverlay()
        self.set_content(self.toast_overlay)

        toolbar = Adw.ToolbarView()
        self.toast_overlay.set_child(toolbar)

        header = Adw.HeaderBar()
        self.btn_check = Gtk.Button(icon_name="view-refresh-symbolic", tooltip_text="Buscar atualizações do sistema")
        self.btn_check.connect("clicked", lambda _b: self.check_system_updates())
        header.pack_start(self.btn_check)

        self.btn_reboot = Gtk.Button(label="Reiniciar Agora")
        self.btn_reboot.add_css_class("destructive-action")
        self.btn_reboot.set_visible(False)
        self.btn_reboot.connect("clicked", lambda _b: self.confirm_reboot())
        header.pack_end(self.btn_reboot)
        toolbar.add_top_bar(header)

        scroll = Gtk.ScrolledWindow()
        clamp = Adw.Clamp(maximum_size=640, margin_top=22, margin_bottom=24, margin_start=18, margin_end=18)
        scroll.set_child(clamp)
        toolbar.set_content(scroll)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        clamp.set_child(root)

        # System Info Card
        hero_group = Adw.PreferencesGroup()
        self.hero_row = Adw.ActionRow(
            title="ZeravoOS 24.04 LTS (macOS Cupertino Edition)",
            subtitle=f"Versão instalada: {self.local_ver}"
        )
        ico = Gtk.Image.new_from_icon_name("zeravos-system-updater")
        ico.set_pixel_size(44)
        self.hero_row.add_prefix(ico)
        self.spinner = Gtk.Spinner()
        self.hero_row.add_suffix(self.spinner)
        hero_group.add(self.hero_row)
        root.append(hero_group)

        # Status & Action Card
        status_group = Adw.PreferencesGroup(title="Status da Atualização do Sistema")
        self.status_row = Adw.ActionRow(
            title="Verificando servidor de atualizações...",
            subtitle="Consultando releases oficiais do ZeravoOS no GitHub"
        )
        self.btn_install = Gtk.Button(label="Baixar e Atualizar Sistema")
        self.btn_install.add_css_class("suggested-action")
        self.btn_install.add_css_class("pill")
        self.btn_install.set_valign(Gtk.Align.CENTER)
        self.btn_install.set_sensitive(False)
        self.btn_install.connect("clicked", lambda _b: self.download_and_install())
        self.status_row.add_suffix(self.btn_install)
        status_group.add(self.status_row)
        root.append(status_group)

        self.progress = Gtk.ProgressBar()
        self.progress.set_visible(False)
        root.append(self.progress)

        self.notes_group = Adw.PreferencesGroup(title="Notas da Última Versão ZeravoOS (GitHub)")
        self.notes_label = Gtk.Label(label="", xalign=0, wrap=True)
        self.notes_label.add_css_class("caption")
        self.notes_label.set_margin_top(8)
        self.notes_label.set_margin_bottom(8)
        self.notes_label.set_margin_start(14)
        self.notes_label.set_margin_end(14)
        notes_box = Gtk.ListBox()
        notes_box.add_css_class("boxed-list")
        notes_box.append(self.notes_label)
        self.notes_group.add(notes_box)
        self.notes_group.set_visible(False)
        root.append(self.notes_group)

        self.expander = Gtk.Expander(label="Registro da atualização do sistema")
        self.log_buf = Gtk.TextBuffer()
        tv = Gtk.TextView(buffer=self.log_buf, editable=False, monospace=True)
        tv.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        log_scroll = Gtk.ScrolledWindow(min_content_height=140)
        log_scroll.set_child(tv)
        self.expander.set_child(log_scroll)
        self.expander.set_visible(False)
        root.append(self.expander)

        GLib.idle_add(self.check_system_updates)

    def _append_log(self, text):
        GLib.idle_add(lambda: self.log_buf.insert(self.log_buf.get_end_iter(), text))

    def check_system_updates(self):
        if self.busy:
            return
        self.busy = True
        self.local_ver = read_local_version()
        self.hero_row.set_subtitle(f"Versão instalada: {self.local_ver}")
        self.btn_check.set_sensitive(False)
        self.btn_install.set_sensitive(False)
        self.spinner.start()
        self.status_row.set_title("Buscando atualizações do ZeravoOS...")
        self.status_row.set_subtitle("Consultando GitHub Releases e pacotes do sistema")

        def worker():
            tag = None
            title = ""
            notes = ""
            tarball = None
            sys_pkgs = []

            try:
                req = urllib.request.Request(
                    GITHUB_LATEST_API,
                    headers={"User-Agent": "ZeravoOS-System-Updater", "Accept": "application/vnd.github+json"}
                )
                with urllib.request.urlopen(req, timeout=12) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    tag = data.get("tag_name")
                    title = data.get("name") or tag or ""
                    notes = (data.get("body") or "").strip()
                    if tag:
                        tarball = f"https://github.com/{GITHUB_REPO}/archive/refs/tags/{tag}.tar.gz"
            except Exception as e:
                self._append_log(f"Aviso ao consultar GitHub: {e}\n")

            try:
                subprocess.run(run_privileged(["apt-get", "update"]), capture_output=True, text=True, check=False)
                res = subprocess.run(["apt", "list", "--upgradable"], capture_output=True, text=True, check=False)
                for line in res.stdout.splitlines():
                    if "/" in line and not line.startswith("Listing"):
                        sys_pkgs.append(line.split("/")[0])
            except Exception:
                pass

            GLib.idle_add(self._on_check_done, tag, title, notes, tarball, sys_pkgs)

        threading.Thread(target=worker, daemon=True).start()

    def _on_check_done(self, tag, title, notes, tarball, sys_pkgs):
        self.busy = False
        self.spinner.stop()
        self.btn_check.set_sensitive(True)
        self.latest_tag = tag
        self.latest_title = title
        self.latest_notes = notes
        self.tarball_url = tarball
        self.sys_updates = sys_pkgs
        self.has_release_update = is_newer_release(tag, self.local_ver)

        if notes:
            header_txt = f"{title}\n\n" if title else ""
            self.notes_label.set_text((header_txt + notes)[:1200])
            self.notes_group.set_visible(True)

        if self.has_release_update:
            extra = f" + {len(sys_pkgs)} pacotes do sistema" if sys_pkgs else ""
            self.status_row.set_title(f"Nova versão do ZeravoOS disponível: {tag}")
            self.status_row.set_subtitle(f"Atualizar de {self.local_ver} para {tag}{extra}")
            self.btn_install.set_label(f"Atualizar para {tag}")
            self.btn_install.set_sensitive(True)
        elif sys_pkgs:
            self.status_row.set_title(f"Atualizações de sistema disponíveis ({len(sys_pkgs)} pacotes)")
            self.status_row.set_subtitle(f"ZeravoOS {self.local_ver} · Melhorias de segurança e kernel")
            self.btn_install.set_label("Baixar e Atualizar Sistema")
            self.btn_install.set_sensitive(True)
        else:
            tag_txt = f"Você já está na versão mais recente ({tag})" if tag else "Sistema atualizado"
            self.status_row.set_title("O ZeravoOS está atualizado")
            self.status_row.set_subtitle(tag_txt)
            self.btn_install.set_label("Atualizado")
            self.btn_install.set_sensitive(False)

        if os.path.exists("/var/run/reboot-required"):
            self.btn_reboot.set_visible(True)

    def _apply_github_release(self):
        """Download the latest ZeravoOS GitHub release tarball and apply desktop/system updates."""
        if not self.tarball_url or not self.latest_tag:
            return True

        self._append_log(f"==> Baixando ZeravoOS {self.latest_tag} do GitHub...\n")
        tmp_dir = tempfile.mkdtemp(prefix="zeravos-ota-")
        try:
            tgz_path = os.path.join(tmp_dir, f"{self.latest_tag}.tar.gz")
            req = urllib.request.Request(self.tarball_url, headers={"User-Agent": "ZeravoOS-System-Updater"})
            with urllib.request.urlopen(req, timeout=60) as resp, open(tgz_path, "wb") as out:
                shutil.copyfileobj(resp, out)

            self._append_log("==> Extraindo pacote de atualização...\n")
            with tarfile.open(tgz_path, "r:gz") as tf:
                tf.extractall(tmp_dir)

            src_root = None
            for entry in os.listdir(tmp_dir):
                full = os.path.join(tmp_dir, entry)
                if os.path.isdir(full) and os.path.exists(os.path.join(full, "config")):
                    src_root = full
                    break
            if not src_root:
                self._append_log("ERRO: Estrutura da release inválida.\n")
                return False

            # Write privileged apply script
            apply_sh = os.path.join(tmp_dir, "apply_update.sh")
            with open(apply_sh, "w", encoding="utf-8") as f:
                f.write(f"""#!/usr/bin/env bash
set -e
SRC="{src_root}"
TAG="{self.latest_tag}"

# 1. ZeravoOS Desktop GNOME Extension
if [ -d "$SRC/config/desktop/gnome/extensions/zeravos-desktop@zeravos.org" ]; then
    rm -rf /usr/share/gnome-shell/extensions/zeravos-desktop@zeravos.org
    cp -r "$SRC/config/desktop/gnome/extensions/zeravos-desktop@zeravos.org" /usr/share/gnome-shell/extensions/
    chmod -R a+rX /usr/share/gnome-shell/extensions/zeravos-desktop@zeravos.org
fi

# 2. ZeravoOS Apps (Appearance, App Updater, System Updater)
if [ -f "$SRC/config/desktop/appearance/zeravos-appearance.py" ]; then
    cp "$SRC/config/desktop/appearance/zeravos-appearance.py" /usr/local/bin/zeravos-appearance
    chmod +x /usr/local/bin/zeravos-appearance
fi
if [ -f "$SRC/config/desktop/updater/zeravos-app-updater.py" ]; then
    cp "$SRC/config/desktop/updater/zeravos-app-updater.py" /usr/local/bin/zeravos-app-updater
    chmod +x /usr/local/bin/zeravos-app-updater
fi
if [ -f "$SRC/config/desktop/updater/zeravos-system-updater.py" ]; then
    cp "$SRC/config/desktop/updater/zeravos-system-updater.py" /usr/local/bin/zeravos-system-updater
    chmod +x /usr/local/bin/zeravos-system-updater
fi

# 3. Desktop entries & URI handlers
for df in "$SRC"/config/desktop/appearance/*.desktop "$SRC"/config/desktop/updater/*.desktop; do
    [ -f "$df" ] && cp "$df" /usr/share/applications/
done

# 4. Icons & Wallpapers
mkdir -p /usr/share/icons/hicolor/scalable/apps /usr/share/icons/hicolor/256x256/apps /usr/share/backgrounds/zeravos
for ic in "$SRC"/assets/icons/*.svg; do
    [ -f "$ic" ] && cp "$ic" /usr/share/icons/hicolor/scalable/apps/
done
for ic in "$SRC"/assets/icons/*.png; do
    [ -f "$ic" ] && cp "$ic" /usr/share/icons/hicolor/256x256/apps/
done
for wp in "$SRC"/assets/wallpapers/*.jpg; do
    [ -f "$wp" ] && cp "$wp" /usr/share/backgrounds/zeravos/
done
gtk-update-icon-cache -f -t /usr/share/icons/hicolor 2>/dev/null || true
update-desktop-database /usr/share/applications 2>/dev/null || true

# 5. GNOME Settings UI Overlays
if [ -d "$SRC/config/desktop/gnome/gcc-overlay" ]; then
    mkdir -p /usr/share/zeravos/gcc-overlay
    cp -r "$SRC/config/desktop/gnome/gcc-overlay/"* /usr/share/zeravos/gcc-overlay/
    chmod -R a+rX /usr/share/zeravos/gcc-overlay
fi

# 6. System dconf defaults
if [ -f "$SRC/config/desktop/gnome/00-zeravos-macos" ]; then
    mkdir -p /etc/dconf/db/local.d
    cp "$SRC/config/desktop/gnome/00-zeravos-macos" /etc/dconf/db/local.d/00-zeravos-macos
    dconf update || true
fi

# 7. Record new ZeravoOS version
cat > /etc/zeravos-release << REL_EOF
ZERAVOS_NAME="ZeravoOS"
ZERAVOS_VERSION="$TAG"
ZERAVOS_EDITION="macOS Cupertino Edition"
REL_EOF
echo "ZeravoOS atualizado para $TAG com sucesso!"
""")
            os.chmod(apply_sh, 0o755)

            self._append_log("==> Aplicando arquivos do sistema ZeravoOS...\n")
            proc = subprocess.Popen(
                run_privileged(["bash", apply_sh]),
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
            )
            for line in proc.stdout:
                self._append_log(line)
            return proc.wait() == 0
        except Exception as e:
            self._append_log(f"ERRO ao baixar/aplicar release: {e}\n")
            return False
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

    def download_and_install(self):
        if self.busy:
            return
        self.busy = True
        self.btn_check.set_sensitive(False)
        self.btn_install.set_sensitive(False)
        self.progress.set_visible(True)
        self.expander.set_visible(True)
        self.log_buf.set_text("")
        self.spinner.start()
        self.status_row.set_title("Baixando e instalando atualização do sistema...")
        self.status_row.set_subtitle("Não desligue o computador durante o processo")

        def pulse():
            if self.busy:
                self.progress.pulse()
                return True
            return False

        GLib.timeout_add(140, pulse)

        def worker():
            ok = True
            if self.has_release_update:
                ok = self._apply_github_release()

            if ok and self.sys_updates:
                self._append_log("\n==> Atualizando pacotes base do sistema (APT)...\n")
                cmd = run_privileged(["env", "DEBIAN_FRONTEND=noninteractive", "apt-get", "dist-upgrade", "-y"])
                proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                for line in proc.stdout:
                    self._append_log(line)
                if proc.wait() != 0:
                    ok = False

            GLib.idle_add(self._on_install_done, ok)

        threading.Thread(target=worker, daemon=True).start()

    def _on_install_done(self, ok):
        self.busy = False
        self.spinner.stop()
        self.progress.set_visible(False)
        self.btn_check.set_sensitive(True)
        if ok:
            self.local_ver = read_local_version()
            self.hero_row.set_subtitle(f"Versão instalada: {self.local_ver}")
            self.status_row.set_title(f"Atualização para {self.local_ver} concluída! Reinício recomendado")
            self.status_row.set_subtitle("Clique em 'Reiniciar Agora' para aplicar todas as novidades")
            self.btn_reboot.set_visible(True)
            self.toast_overlay.add_toast(Adw.Toast.new(f"ZeravoOS atualizado para {self.local_ver}! Você já pode reiniciar."))
        else:
            self.btn_install.set_sensitive(True)
            self.status_row.set_title("Falha ao instalar atualização do sistema")
            self.status_row.set_subtitle("Verifique o registro abaixo para mais detalhes")

    def confirm_reboot(self):
        dlg = Adw.MessageDialog(
            transient_for=self,
            heading="Reiniciar o ZeravoOS?",
            body="O sistema será reiniciado agora para concluir a atualização."
        )
        dlg.add_response("cancel", "Depois")
        dlg.add_response("reboot", "Reiniciar Agora")
        dlg.set_response_appearance("reboot", Adw.ResponseAppearance.DESTRUCTIVE)

        def on_resp(_d, resp):
            if resp == "reboot":
                subprocess.run(["systemctl", "reboot"], check=False)

        dlg.connect("response", on_resp)
        dlg.present()


class SystemUpdaterApp(Adw.Application):
    def __init__(self):
        super().__init__(application_id="org.zeravos.SystemUpdater")

    def do_activate(self):
        win = self.props.active_window
        if not win:
            win = SystemUpdaterWindow(self)
        win.present()


if __name__ == "__main__":
    SystemUpdaterApp().run(None)
