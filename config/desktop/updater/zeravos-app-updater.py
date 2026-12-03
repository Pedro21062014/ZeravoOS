#!/usr/bin/env python3
"""
ZeravoOS App Updater — Atualiza todos os aplicativos e pacotes instalados.
"""
import os
import shutil
import subprocess
import threading
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib


def run_privileged(cmd_list):
    """Run command with sudo -n if passwordless is allowed, otherwise pkexec."""
    if os.geteuid() == 0:
        return cmd_list
    test = subprocess.run(["sudo", "-n", "true"], capture_output=True)
    if test.returncode == 0:
        return ["sudo", "-n"] + cmd_list
    if shutil.which("pkexec"):
        return ["pkexec"] + cmd_list
    return ["sudo"] + cmd_list


class AppUpdaterWindow(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Atualizações de Aplicativos")
        self.set_icon_name("zeravos-app-updater")
        self.set_default_size(680, 560)
        self.updates = []
        self.flatpak_updates = []
        self.busy = False

        self.toast_overlay = Adw.ToastOverlay()
        self.set_content(self.toast_overlay)

        toolbar = Adw.ToolbarView()
        self.toast_overlay.set_child(toolbar)

        header = Adw.HeaderBar()
        self.btn_refresh = Gtk.Button(icon_name="view-refresh-symbolic", tooltip_text="Buscar atualizações")
        self.btn_refresh.connect("clicked", lambda _b: self.check_updates())
        header.pack_start(self.btn_refresh)

        self.btn_update_all = Gtk.Button(label="Atualizar Tudo")
        self.btn_update_all.add_css_class("suggested-action")
        self.btn_update_all.set_sensitive(False)
        self.btn_update_all.connect("clicked", lambda _b: self.install_all())
        header.pack_end(self.btn_update_all)
        toolbar.add_top_bar(header)

        scroll = Gtk.ScrolledWindow()
        clamp = Adw.Clamp(maximum_size=640, margin_top=20, margin_bottom=24, margin_start=18, margin_end=18)
        scroll.set_child(clamp)
        toolbar.set_content(scroll)

        self.root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        clamp.set_child(self.root)

        self.status_banner = Adw.ActionRow(
            title="Verificando atualizações...",
            subtitle="Buscando novos pacotes APT e Flatpak disponíveis"
        )
        self.spinner = Gtk.Spinner()
        self.status_banner.add_prefix(self.spinner)
        banner_group = Adw.PreferencesGroup()
        banner_group.add(self.status_banner)
        self.root.append(banner_group)

        self.progress = Gtk.ProgressBar()
        self.progress.set_visible(False)
        self.root.append(self.progress)

        self.list_container = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.root.append(self.list_container)

        self.expander = Gtk.Expander(label="Detalhes da instalação")
        self.log_buf = Gtk.TextBuffer()
        tv = Gtk.TextView(buffer=self.log_buf, editable=False, monospace=True)
        tv.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        log_scroll = Gtk.ScrolledWindow(min_content_height=140)
        log_scroll.set_child(tv)
        self.expander.set_child(log_scroll)
        self.expander.set_visible(False)
        self.root.append(self.expander)

        GLib.idle_add(self.check_updates)

    def _clear_list(self):
        child = self.list_container.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self.list_container.remove(child)
            child = nxt

    def _append_log(self, text):
        GLib.idle_add(lambda: self.log_buf.insert(self.log_buf.get_end_iter(), text))

    def check_updates(self):
        if self.busy:
            return
        self.busy = True
        self.btn_refresh.set_sensitive(False)
        self.btn_update_all.set_sensitive(False)
        self.spinner.start()
        self.status_banner.set_title("Verificando atualizações...")
        self.status_banner.set_subtitle("Consultando repositórios de aplicativos")
        self._clear_list()

        def worker():
            apt_list = []
            fp_list = []
            try:
                subprocess.run(run_privileged(["apt-get", "update"]), capture_output=True, text=True, check=False)
                res = subprocess.run(["apt", "list", "--upgradable"], capture_output=True, text=True, check=False)
                for line in res.stdout.splitlines():
                    if "/" in line and not line.startswith("Listing"):
                        parts = line.split()
                        pkg = parts[0].split("/")[0]
                        new_ver = parts[1] if len(parts) > 1 else ""
                        cur_ver = ""
                        if "[upgradable from:" in line:
                            cur_ver = line.split("[upgradable from:")[1].strip(" ]")
                        apt_list.append((pkg, cur_ver, new_ver))
            except Exception as e:
                self._append_log(f"Erro ao verificar APT: {e}\n")

            if shutil.which("flatpak"):
                try:
                    res = subprocess.run(
                        ["flatpak", "remote-ls", "--updates", "--columns=application,version"],
                        capture_output=True, text=True, check=False
                    )
                    for line in res.stdout.splitlines():
                        cols = line.strip().split("\t")
                        if cols and cols[0]:
                            fp_list.append((cols[0], "", cols[1] if len(cols) > 1 else "nova versão"))
                except Exception:
                    pass

            GLib.idle_add(self._on_check_done, apt_list, fp_list)

        threading.Thread(target=worker, daemon=True).start()

    def _on_check_done(self, apt_list, fp_list):
        self.busy = False
        self.spinner.stop()
        self.btn_refresh.set_sensitive(True)
        self.updates = apt_list
        self.flatpak_updates = fp_list
        total = len(apt_list) + len(fp_list)
        self._clear_list()

        if total == 0:
            self.status_banner.set_title("Todos os aplicativos estão atualizados")
            self.status_banner.set_subtitle("Nenhuma atualização pendente no momento")
            self.btn_update_all.set_sensitive(False)
            status = Adw.StatusPage(
                icon_name="emblem-ok-symbolic",
                title="Tudo em dia",
                description="Seus aplicativos já estão na versão mais recente."
            )
            self.list_container.append(status)
        else:
            self.status_banner.set_title(f"{total} atualizações disponíveis")
            self.status_banner.set_subtitle("Clique em 'Atualizar Tudo' para instalar todas de uma vez")
            self.btn_update_all.set_sensitive(True)

            if apt_list:
                grp = Adw.PreferencesGroup(title=f"Pacotes e Aplicativos ({len(apt_list)})")
                for pkg, cur_v, new_v in apt_list[:80]:
                    sub = f"{cur_v} → {new_v}" if cur_v else new_v
                    row = Adw.ActionRow(title=pkg, subtitle=sub)
                    row.add_prefix(Gtk.Image.new_from_icon_name("package-x-generic-symbolic"))
                    grp.add(row)
                self.list_container.append(grp)

            if fp_list:
                grp_fp = Adw.PreferencesGroup(title=f"Aplicativos Flatpak ({len(fp_list)})")
                for app_id, _c, new_v in fp_list:
                    row = Adw.ActionRow(title=app_id, subtitle=new_v)
                    row.add_prefix(Gtk.Image.new_from_icon_name("system-software-install-symbolic"))
                    grp_fp.add(row)
                self.list_container.append(grp_fp)

    def install_all(self):
        if self.busy:
            return
        self.busy = True
        self.btn_refresh.set_sensitive(False)
        self.btn_update_all.set_sensitive(False)
        self.progress.set_visible(True)
        self.expander.set_visible(True)
        self.log_buf.set_text("")
        self.spinner.start()
        self.status_banner.set_title("Atualizando aplicativos...")
        self.status_banner.set_subtitle("Baixando e instalando todas as atualizações")

        def pulse():
            if self.busy:
                self.progress.pulse()
                return True
            return False

        GLib.timeout_add(140, pulse)

        def worker():
            ok = True
            if self.updates:
                cmd = run_privileged(["env", "DEBIAN_FRONTEND=noninteractive", "apt-get", "upgrade", "-y"])
                proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                for line in proc.stdout:
                    self._append_log(line)
                if proc.wait() != 0:
                    ok = False

            if self.flatpak_updates and shutil.which("flatpak"):
                proc = subprocess.Popen(["flatpak", "update", "-y"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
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
        self.btn_refresh.set_sensitive(True)
        if ok:
            self.toast_overlay.add_toast(Adw.Toast.new("Todos os aplicativos foram atualizados!"))
            self.check_updates()
        else:
            self.btn_update_all.set_sensitive(True)
            self.status_banner.set_title("Erro ao atualizar alguns aplicativos")
            self.status_banner.set_subtitle("Abra 'Detalhes da instalação' abaixo para ver o log")


class AppUpdaterApp(Adw.Application):
    def __init__(self):
        super().__init__(application_id="org.zeravos.AppUpdater")

    def do_activate(self):
        win = self.props.active_window
        if not win:
            win = AppUpdaterWindow(self)
        win.present()


if __name__ == "__main__":
    AppUpdaterApp().run(None)
