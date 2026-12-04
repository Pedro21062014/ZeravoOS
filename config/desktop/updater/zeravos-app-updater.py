#!/usr/bin/env python3
"""
ZeravoOS App Updater & Manager — Atualiza e gerencia todos os aplicativos instalados.
"""
import os
import shlex
import shutil
import subprocess
import sys
import threading
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, Gio, GLib

PROTECTED_DESKTOP_IDS = {
    "org.gnome.nautilus.desktop",
    "org.gnome.settings.desktop",
    "gnome-control-center.desktop",
    "org.gnome.terminal.desktop",
    "org.gnome.software.desktop",
    "zeravos-appearance.desktop",
    "zeravos-app-updater.desktop",
    "zeravos-system-updater.desktop",
    "calamares.desktop",
    "gnome-ubuntu-panel.desktop",
    "org.gnome.tweaks.desktop",
}

PROTECTED_PACKAGES = {
    "nautilus", "gnome-control-center", "gnome-terminal", "gnome-software",
    "gnome-shell", "ubuntu-session", "gdm3", "xorg", "systemd", "sudo", "apt",
    "calamares", "gnome-tweaks", "python3", "bash", "zsh", "coreutils",
}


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


def is_system_app(desktop_id, pkg_name):
    did = (desktop_id or "").lower()
    if did in PROTECTED_DESKTOP_IDS:
        return True
    if did.startswith("gnome-") or did.startswith("org.gnome.settings") or did.startswith("zeravos-"):
        return True
    if pkg_name and pkg_name.lower() in PROTECTED_PACKAGES:
        return True
    return False


def resolve_package_for_app(app_info):
    """Resolve APT package or Flatpak ID for a Gio.AppInfo."""
    try:
        did = app_info.get_id() or ""
        # Flatpak apps usually have X-Flatpak in desktop file or run via flatpak
        cmd = app_info.get_commandline() or ""
        if "flatpak run" in cmd:
            for tok in shlex.split(cmd):
                if "." in tok and not tok.startswith("-"):
                    return ("flatpak", tok)

        exe = app_info.get_executable() or ""
        if exe:
            exe_path = shutil.which(exe) if not os.path.isabs(exe) else exe
            if exe_path and os.path.exists(exe_path):
                res = subprocess.run(["dpkg", "-S", exe_path], capture_output=True, text=True, check=False)
                if res.returncode == 0 and ":" in res.stdout:
                    return ("apt", res.stdout.split(":", 1)[0].strip())

        fn = app_info.get_filename() if hasattr(app_info, "get_filename") else None
        if fn and os.path.exists(fn):
            res = subprocess.run(["dpkg", "-S", fn], capture_output=True, text=True, check=False)
            if res.returncode == 0 and ":" in res.stdout:
                return ("apt", res.stdout.split(":", 1)[0].strip())
    except Exception:
        pass
    return (None, None)


class AppUpdaterWindow(Adw.ApplicationWindow):
    def __init__(self, app, start_tab="updates"):
        super().__init__(application=app, title="Aplicativos ZeravoOS")
        self.set_icon_name("zeravos-app-updater")
        self.set_default_size(720, 580)
        self.updates = []
        self.flatpak_updates = []
        self.busy = False
        self.all_apps = []

        self.toast_overlay = Adw.ToastOverlay()
        self.set_content(self.toast_overlay)

        toolbar = Adw.ToolbarView()
        self.toast_overlay.set_child(toolbar)

        self.stack = Adw.ViewStack()
        switcher = Adw.ViewSwitcher(stack=self.stack, policy=Adw.ViewSwitcherPolicy.WIDE)

        header = Adw.HeaderBar()
        header.set_title_widget(switcher)

        self.btn_refresh = Gtk.Button(icon_name="view-refresh-symbolic", tooltip_text="Buscar atualizações")
        self.btn_refresh.connect("clicked", lambda _b: self.check_updates())
        header.pack_start(self.btn_refresh)

        self.btn_update_all = Gtk.Button(label="Atualizar Tudo")
        self.btn_update_all.add_css_class("suggested-action")
        self.btn_update_all.set_sensitive(False)
        self.btn_update_all.connect("clicked", lambda _b: self.install_all())
        header.pack_end(self.btn_update_all)
        toolbar.add_top_bar(header)
        toolbar.set_content(self.stack)

        p1 = self.stack.add_titled(self._build_updates_page(), "updates", "Atualizações")
        p1.set_icon_name("software-update-available-symbolic")

        p2 = self.stack.add_titled(self._build_apps_page(), "apps", "Apps Instalados")
        p2.set_icon_name("view-app-grid-symbolic")

        self.stack.connect("notify::visible-child-name", self._on_tab_changed)
        if start_tab == "apps":
            self.stack.set_visible_child_name("apps")

        GLib.idle_add(self.check_updates)
        GLib.idle_add(self._load_installed_apps)

    def _on_tab_changed(self, stack, _param):
        is_updates = stack.get_visible_child_name() == "updates"
        self.btn_refresh.set_visible(is_updates)
        self.btn_update_all.set_visible(is_updates)

    def _build_updates_page(self):
        scroll = Gtk.ScrolledWindow()
        clamp = Adw.Clamp(maximum_size=640, margin_top=20, margin_bottom=24, margin_start=18, margin_end=18)
        scroll.set_child(clamp)

        self.root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        clamp.set_child(self.root)

        self.status_banner = Adw.ActionRow(
            title="Verificando atualizações...",
            subtitle="Buscando atualizações de aplicativos, pacotes e segurança (APT e Flatpak)"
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
        return scroll

    def _build_apps_page(self):
        self.apps_nav = Gtk.Stack(transition_type=Gtk.StackTransitionType.SLIDE_LEFT_RIGHT)

        # List View
        list_scroll = Gtk.ScrolledWindow()
        clamp = Adw.Clamp(maximum_size=640, margin_top=18, margin_bottom=24, margin_start=18, margin_end=18)
        list_scroll.set_child(clamp)

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        clamp.set_child(vbox)

        self.search_entry = Gtk.SearchEntry(placeholder_text="Buscar aplicativo instalado...")
        self.search_entry.connect("search-changed", lambda _e: self._render_apps_list())
        vbox.append(self.search_entry)

        self.apps_group = Adw.PreferencesGroup(
            title="Aplicativos Instalados",
            description="Clique em um aplicativo para ver detalhes ou desinstalar"
        )
        self.apps_listbox = Gtk.ListBox()
        self.apps_listbox.add_css_class("boxed-list")
        self.apps_listbox.set_selection_mode(Gtk.SelectionMode.NONE)
        vbox.append(self.apps_listbox)

        self.apps_nav.add_named(list_scroll, "list")

        # Detail View
        detail_scroll = Gtk.ScrolledWindow()
        d_clamp = Adw.Clamp(maximum_size=600, margin_top=18, margin_bottom=24, margin_start=18, margin_end=18)
        detail_scroll.set_child(d_clamp)

        self.detail_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        d_clamp.set_child(self.detail_box)
        self.apps_nav.add_named(detail_scroll, "detail")

        return self.apps_nav

    def _load_installed_apps(self):
        apps = []
        seen = set()
        for info in Gio.AppInfo.get_all():
            try:
                if not info.should_show():
                    continue
                did = info.get_id() or info.get_name()
                if did in seen:
                    continue
                seen.add(did)
                apps.append(info)
            except Exception:
                continue
        apps.sort(key=lambda a: (a.get_display_name() or a.get_name() or "").lower())
        self.all_apps = apps
        self._render_apps_list()

    def _render_apps_list(self):
        child = self.apps_listbox.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self.apps_listbox.remove(child)
            child = nxt

        q = (self.search_entry.get_text() or "").strip().lower()
        for info in self.all_apps:
            name = info.get_display_name() or info.get_name() or ""
            desc = info.get_description() or ""
            if q and q not in name.lower() and q not in desc.lower():
                continue

            row = Adw.ActionRow(title=GLib.markup_escape_text(name), subtitle=GLib.markup_escape_text(desc))
            row.set_activatable(True)

            gicon = info.get_icon()
            ico = Gtk.Image.new_from_gicon(gicon) if gicon else Gtk.Image.new_from_icon_name("application-x-executable")
            ico.set_pixel_size(32)
            row.add_prefix(ico)

            if is_system_app(info.get_id(), None):
                badge = Gtk.Label(label="Sistema")
                badge.add_css_class("caption")
                badge.add_css_class("dim-label")
                badge.set_valign(Gtk.Align.CENTER)
                row.add_suffix(badge)

            arrow = Gtk.Image.new_from_icon_name("go-next-symbolic")
            row.add_suffix(arrow)
            row.connect("activated", lambda _r, a=info: self._open_app_detail(a))
            self.apps_listbox.append(row)

    def _open_app_detail(self, info):
        child = self.detail_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self.detail_box.remove(child)
            child = nxt

        back_btn = Gtk.Button(label="← Voltar para Apps")
        back_btn.set_halign(Gtk.Align.START)
        back_btn.add_css_class("flat")
        back_btn.connect("clicked", lambda _b: self.apps_nav.set_visible_child_name("list"))
        self.detail_box.append(back_btn)

        hero = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, halign=Gtk.Align.CENTER)
        gicon = info.get_icon()
        ico = Gtk.Image.new_from_gicon(gicon) if gicon else Gtk.Image.new_from_icon_name("application-x-executable")
        ico.set_pixel_size(72)
        hero.append(ico)

        name = info.get_display_name() or info.get_name() or "Aplicativo"
        title_lbl = Gtk.Label(label=name)
        title_lbl.add_css_class("title-1")
        hero.append(title_lbl)

        desc = info.get_description() or "Aplicativo instalado no ZeravoOS"
        desc_lbl = Gtk.Label(label=desc, wrap=True, justify=Gtk.Justification.CENTER)
        desc_lbl.add_css_class("dim-label")
        hero.append(desc_lbl)

        kind, pkg_name = resolve_package_for_app(info)
        sys_protected = is_system_app(info.get_id(), pkg_name)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12, halign=Gtk.Align.CENTER)
        btn_row.set_margin_top(8)

        btn_open = Gtk.Button()
        btn_open.set_child(Adw.ButtonContent(icon_name="media-playback-start-symbolic", label="Abrir"))
        btn_open.add_css_class("pill")
        btn_open.add_css_class("suggested-action")
        btn_open.connect("clicked", lambda _b: self._launch_app(info))
        btn_row.append(btn_open)

        if not sys_protected and kind in ("apt", "flatpak") and pkg_name:
            btn_del = Gtk.Button()
            btn_del.set_child(Adw.ButtonContent(icon_name="user-trash-symbolic", label="Desinstalar"))
            btn_del.add_css_class("pill")
            btn_del.add_css_class("destructive-action")
            btn_del.connect("clicked", lambda _b: self._confirm_uninstall(name, kind, pkg_name))
            btn_row.append(btn_del)

        hero.append(btn_row)
        self.detail_box.append(hero)

        info_grp = Adw.PreferencesGroup(title="Informações do Aplicativo")
        info_grp.add(Adw.ActionRow(title="Identificador", subtitle=info.get_id() or "—"))
        if pkg_name:
            info_grp.add(Adw.ActionRow(title="Pacote", subtitle=f"{pkg_name} ({kind.upper()})"))
        if sys_protected:
            prot_row = Adw.ActionRow(
                title="Aplicativo do Sistema",
                subtitle="Protegido contra remoção para manter a estabilidade do ZeravoOS"
            )
            prot_row.add_prefix(Gtk.Image.new_from_icon_name("security-high-symbolic"))
            info_grp.add(prot_row)
        self.detail_box.append(info_grp)

        self.apps_nav.set_visible_child_name("detail")

    def _launch_app(self, info):
        try:
            info.launch([], None)
        except Exception as e:
            self.toast_overlay.add_toast(Adw.Toast.new(f"Não foi possível abrir: {e}"))

    def _confirm_uninstall(self, name, kind, pkg_name):
        dlg = Adw.MessageDialog(
            transient_for=self,
            heading=f"Desinstalar {name}?",
            body=f"O pacote '{pkg_name}' será removido do sistema."
        )
        dlg.add_response("cancel", "Cancelar")
        dlg.add_response("delete", "Desinstalar")
        dlg.set_response_appearance("delete", Adw.ResponseAppearance.DESTRUCTIVE)
        dlg.set_default_response("cancel")

        def on_resp(_d, resp):
            if resp == "delete":
                self._run_uninstall(name, kind, pkg_name)

        dlg.connect("response", on_resp)
        dlg.present()

    def _run_uninstall(self, name, kind, pkg_name):
        self.toast_overlay.add_toast(Adw.Toast.new(f"Desinstalando {name}..."))

        def worker():
            if kind == "flatpak":
                cmd = ["flatpak", "uninstall", "-y", pkg_name]
            else:
                cmd = run_privileged(["env", "DEBIAN_FRONTEND=noninteractive", "apt-get", "remove", "-y", pkg_name])
            res = subprocess.run(cmd, capture_output=True, text=True, check=False)
            GLib.idle_add(self._on_uninstall_done, name, res.returncode == 0)

        threading.Thread(target=worker, daemon=True).start()

    def _on_uninstall_done(self, name, ok):
        if ok:
            self.toast_overlay.add_toast(Adw.Toast.new(f"{name} desinstalado com sucesso!"))
            self.apps_nav.set_visible_child_name("list")
            self._load_installed_apps()
        else:
            self.toast_overlay.add_toast(Adw.Toast.new(f"Erro ao desinstalar {name}"))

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
                cmd = run_privileged(["env", "DEBIAN_FRONTEND=noninteractive", "apt-get", "dist-upgrade", "-y"])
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
    def __init__(self, start_tab="updates"):
        super().__init__(application_id="org.zeravos.AppUpdater")
        self.start_tab = start_tab

    def do_activate(self):
        win = self.props.active_window
        if not win:
            win = AppUpdaterWindow(self, start_tab=self.start_tab)
        elif self.start_tab == "apps":
            win.stack.set_visible_child_name("apps")
        win.present()


if __name__ == "__main__":
    tab = "apps" if "--apps" in sys.argv else "updates"
    AppUpdaterApp(start_tab=tab).run(None)
