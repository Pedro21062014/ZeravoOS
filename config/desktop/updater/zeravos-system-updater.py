#!/usr/bin/env python3
"""
ZeravoOS System Updater — Verifica atualizações do sistema ZeravoOS, baixa/instala e permite reiniciar.
"""
import json
import os
import shutil
import subprocess
import threading
import urllib.request
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib

GITHUB_LATEST_API = "https://api.github.com/repos/Pedro21062014/ZeravoOS/releases/latest"


def read_local_version():
    for p in ("/etc/zeravos-release", "/etc/os-release"):
        if os.path.exists(p):
            try:
                txt = open(p, encoding="utf-8").read()
                for line in txt.splitlines():
                    if line.startswith("ZERAVOS_VERSION=") or line.startswith("VERSION_ID="):
                        return line.split("=", 1)[1].strip().strip('"')
            except Exception:
                pass
    return "24.04 LTS"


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
        self.set_default_size(660, 540)
        self.busy = False
        self.sys_updates = []
        self.latest_tag = None
        self.latest_notes = ""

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
        clamp = Adw.Clamp(maximum_size=620, margin_top=22, margin_bottom=24, margin_start=18, margin_end=18)
        scroll.set_child(clamp)
        toolbar.set_content(scroll)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        clamp.set_child(root)

        # System Info Card
        hero_group = Adw.PreferencesGroup()
        self.hero_row = Adw.ActionRow(
            title="ZeravoOS 24.04 LTS (macOS Cupertino Edition)",
            subtitle=f"Versão instalada: {read_local_version()}"
        )
        ico = Gtk.Image.new_from_icon_name("zeravos-system-updater")
        ico.set_pixel_size(40)
        self.hero_row.add_prefix(ico)
        self.spinner = Gtk.Spinner()
        self.hero_row.add_suffix(self.spinner)
        hero_group.add(self.hero_row)
        root.append(hero_group)

        # Status & Action Card
        status_group = Adw.PreferencesGroup(title="Status da Atualização do Sistema")
        self.status_row = Adw.ActionRow(
            title="Verificando servidor de atualizações...",
            subtitle="Consultando base do sistema e releases oficiais do ZeravoOS"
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

        self.notes_group = Adw.PreferencesGroup(title="Notas da Última Versão ZeravoOS")
        self.notes_label = Gtk.Label(label="", xalign=0, wrap=True)
        self.notes_label.add_css_class("caption")
        self.notes_label.set_margin_top(6)
        self.notes_label.set_margin_bottom(6)
        self.notes_label.set_margin_start(12)
        self.notes_label.set_margin_end(12)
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
        self.btn_check.set_sensitive(False)
        self.btn_install.set_sensitive(False)
        self.spinner.start()
        self.status_row.set_title("Buscando atualizações do sistema...")
        self.status_row.set_subtitle("Verificando kernel, segurança e versão ZeravoOS")

        def worker():
            tag = None
            notes = ""
            sys_pkgs = []

            try:
                req = urllib.request.Request(GITHUB_LATEST_API, headers={"User-Agent": "ZeravoOS-Updater"})
                with urllib.request.urlopen(req, timeout=8) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    tag = data.get("tag_name")
                    notes = (data.get("body") or "").strip()
            except Exception:
                pass

            try:
                subprocess.run(run_privileged(["apt-get", "update"]), capture_output=True, text=True, check=False)
                res = subprocess.run(["apt", "list", "--upgradable"], capture_output=True, text=True, check=False)
                for line in res.stdout.splitlines():
                    if "/" in line and not line.startswith("Listing"):
                        sys_pkgs.append(line.split("/")[0])
            except Exception:
                pass

            GLib.idle_add(self._on_check_done, tag, notes, sys_pkgs)

        threading.Thread(target=worker, daemon=True).start()

    def _on_check_done(self, tag, notes, sys_pkgs):
        self.busy = False
        self.spinner.stop()
        self.btn_check.set_sensitive(True)
        self.latest_tag = tag
        self.latest_notes = notes
        self.sys_updates = sys_pkgs

        if notes:
            self.notes_label.set_text(notes[:900])
            self.notes_group.set_visible(True)

        if sys_pkgs:
            tag_txt = f" · Release {tag}" if tag else ""
            self.status_row.set_title(f"Atualização do sistema disponível ({len(sys_pkgs)} pacotes){tag_txt}")
            self.status_row.set_subtitle("Inclui melhorias de segurança, kernel e componentes do ZeravoOS")
            self.btn_install.set_sensitive(True)
        else:
            tag_txt = f"Última release online: {tag}" if tag else "Sistema base em dia"
            self.status_row.set_title("O ZeravoOS está atualizado")
            self.status_row.set_subtitle(tag_txt)
            self.btn_install.set_sensitive(False)

        if os.path.exists("/var/run/reboot-required"):
            self.btn_reboot.set_visible(True)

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
            cmd = run_privileged(["env", "DEBIAN_FRONTEND=noninteractive", "apt-get", "dist-upgrade", "-y"])
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            for line in proc.stdout:
                self._append_log(line)
            ok = proc.wait() == 0
            GLib.idle_add(self._on_install_done, ok)

        threading.Thread(target=worker, daemon=True).start()

    def _on_install_done(self, ok):
        self.busy = False
        self.spinner.stop()
        self.progress.set_visible(False)
        self.btn_check.set_sensitive(True)
        if ok:
            self.status_row.set_title("Atualização concluída! Reinício recomendado")
            self.status_row.set_subtitle("Clique em 'Reiniciar Agora' para aplicar todas as novidades")
            self.btn_reboot.set_visible(True)
            self.toast_overlay.add_toast(Adw.Toast.new("Sistema atualizado! Você já pode reiniciar."))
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
