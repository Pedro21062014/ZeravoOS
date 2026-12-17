#!/usr/bin/env python3
"""
ZeravoOS Software Updates & App Manager — Selecione exatamente quais pacotes,
atualizações de segurança e aplicativos deseja atualizar, ou gerencie apps instalados.
"""
import os
import shlex
import shutil
import subprocess
import sys
import threading
import gi

sys.path.insert(0, "/usr/local/lib/zeravos")
from i18n import T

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
    "zeravos-clipboard.desktop",
    "zeravos-hello.desktop",
    "zeravos-security.desktop",
    "calamares.desktop",
    "gnome-ubuntu-panel.desktop",
    "org.gnome.tweaks.desktop",
}

PROTECTED_PACKAGES = {
    "nautilus", "gnome-control-center", "gnome-terminal", "gnome-software",
    "gnome-shell", "ubuntu-session", "gdm3", "xorg", "systemd", "sudo", "apt",
    "calamares", "gnome-tweaks", "python3", "bash", "zsh", "coreutils",
    "ufw", "clamav", "clamav-freshclam", "clamtk",
}


def run_privileged(cmd_list):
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
    try:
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
        super().__init__(application=app, title=T("app_upd_title"))
        self.set_icon_name("zeravos-app-updater")
        self.set_default_size(740, 600)
        self.updates = []
        self.flatpak_updates = []
        self.apt_checks = {}
        self.fp_checks = {}
        self.busy = False
        self.all_apps = []
        self._bulk_toggling = False

        self.toast_overlay = Adw.ToastOverlay()
        self.set_content(self.toast_overlay)

        toolbar = Adw.ToolbarView()
        self.toast_overlay.set_child(toolbar)

        self.stack = Adw.ViewStack()
        switcher = Adw.ViewSwitcher(stack=self.stack, policy=Adw.ViewSwitcherPolicy.WIDE)

        header = Adw.HeaderBar()
        header.set_title_widget(switcher)

        self.btn_refresh = Gtk.Button(icon_name="view-refresh-symbolic", tooltip_text=T("check_updates"))
        self.btn_refresh.connect("clicked", lambda _b: self.check_updates())
        header.pack_start(self.btn_refresh)

        self.btn_select_all = Gtk.Button(label=T("select_all"))
        self.btn_select_all.set_visible(False)
        self.btn_select_all.connect("clicked", lambda _b: self.toggle_select_all())
        header.pack_end(self.btn_select_all)

        self.btn_update_sel = Gtk.Button(label=T("update_selected_zero"))
        self.btn_update_sel.add_css_class("suggested-action")
        self.btn_update_sel.set_sensitive(False)
        self.btn_update_sel.connect("clicked", lambda _b: self.install_selected())
        header.pack_end(self.btn_update_sel)

        toolbar.add_top_bar(header)
        toolbar.set_content(self.stack)

        p1 = self.stack.add_titled(self._build_updates_page(), "updates", T("tab_updates"))
        p1.set_icon_name("software-update-available-symbolic")

        p2 = self.stack.add_titled(self._build_apps_page(), "apps", T("tab_installed"))
        p2.set_icon_name("view-app-grid-symbolic")

        self.stack.connect("notify::visible-child-name", self._on_tab_changed)
        if start_tab == "apps":
            self.stack.set_visible_child_name("apps")

        GLib.idle_add(self.check_updates)
        GLib.idle_add(self._load_installed_apps)

    def _on_tab_changed(self, stack, _param):
        is_updates = stack.get_visible_child_name() == "updates"
        self.btn_refresh.set_visible(is_updates)
        self.btn_update_sel.set_visible(is_updates)
        has_items = bool(self.apt_checks or self.fp_checks)
        self.btn_select_all.set_visible(is_updates and has_items)

    def _build_updates_page(self):
        scroll = Gtk.ScrolledWindow()
        clamp = Adw.Clamp(maximum_size=660, margin_top=20, margin_bottom=24, margin_start=18, margin_end=18)
        scroll.set_child(clamp)

        self.root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        clamp.set_child(self.root)

        self.status_banner = Adw.ActionRow(
            title=T("checking_updates"),
            subtitle=T("checking_sub")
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

        self.expander = Gtk.Expander(label=T("install_details"))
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

        list_scroll = Gtk.ScrolledWindow()
        clamp = Adw.Clamp(maximum_size=660, margin_top=18, margin_bottom=24, margin_start=18, margin_end=18)
        list_scroll.set_child(clamp)

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        clamp.set_child(vbox)

        self.search_entry = Gtk.SearchEntry(placeholder_text=T("search_apps"))
        self.search_entry.connect("search-changed", lambda _e: self._render_apps_list())
        vbox.append(self.search_entry)

        self.apps_listbox = Gtk.ListBox()
        self.apps_listbox.add_css_class("boxed-list")
        self.apps_listbox.set_selection_mode(Gtk.SelectionMode.NONE)
        vbox.append(self.apps_listbox)

        self.apps_nav.add_named(list_scroll, "list")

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
                badge = Gtk.Label(label=T("system"))
                badge.add_css_class("caption")
                badge.add_css_class("dim-label")
                badge.set_valign(Gtk.Align.CENTER)
                row.add_suffix(badge)

            row.add_suffix(Gtk.Image.new_from_icon_name("go-next-symbolic"))
            row.connect("activated", lambda _r, a=info: self._open_app_detail(a))
            self.apps_listbox.append(row)

    def _open_app_detail(self, info):
        child = self.detail_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self.detail_box.remove(child)
            child = nxt

        back_btn = Gtk.Button(label=T("back_apps"))
        back_btn.set_halign(Gtk.Align.START)
        back_btn.add_css_class("flat")
        back_btn.connect("clicked", lambda _b: self.apps_nav.set_visible_child_name("list"))
        self.detail_box.append(back_btn)

        hero = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, halign=Gtk.Align.CENTER)
        gicon = info.get_icon()
        ico = Gtk.Image.new_from_gicon(gicon) if gicon else Gtk.Image.new_from_icon_name("application-x-executable")
        ico.set_pixel_size(72)
        hero.append(ico)

        name = info.get_display_name() or info.get_name() or "App"
        title_lbl = Gtk.Label(label=name)
        title_lbl.add_css_class("title-1")
        hero.append(title_lbl)

        desc = info.get_description() or ""
        if desc:
            desc_lbl = Gtk.Label(label=desc, wrap=True, justify=Gtk.Justification.CENTER)
            desc_lbl.add_css_class("dim-label")
            hero.append(desc_lbl)

        kind, pkg_name = resolve_package_for_app(info)
        sys_protected = is_system_app(info.get_id(), pkg_name)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12, halign=Gtk.Align.CENTER)
        btn_row.set_margin_top(8)

        btn_open = Gtk.Button()
        btn_open.set_child(Adw.ButtonContent(icon_name="media-playback-start-symbolic", label=T("open")))
        btn_open.add_css_class("pill")
        btn_open.add_css_class("suggested-action")
        btn_open.connect("clicked", lambda _b: self._launch_app(info))
        btn_row.append(btn_open)

        if not sys_protected and kind in ("apt", "flatpak") and pkg_name:
            btn_del = Gtk.Button()
            btn_del.set_child(Adw.ButtonContent(icon_name="user-trash-symbolic", label=T("uninstall")))
            btn_del.add_css_class("pill")
            btn_del.add_css_class("destructive-action")
            btn_del.connect("clicked", lambda _b: self._confirm_uninstall(name, kind, pkg_name))
            btn_row.append(btn_del)

        hero.append(btn_row)
        self.detail_box.append(hero)

        info_grp = Adw.PreferencesGroup(title=T("app_info"))
        info_grp.add(Adw.ActionRow(title=T("app_id"), subtitle=info.get_id() or "—"))
        if pkg_name:
            info_grp.add(Adw.ActionRow(title=T("pkg_label"), subtitle=f"{pkg_name} ({kind.upper()})"))
        if sys_protected:
            prot_row = Adw.ActionRow(title=T("sys_app"), subtitle=T("sys_app_desc"))
            prot_row.add_prefix(Gtk.Image.new_from_icon_name("security-high-symbolic"))
            info_grp.add(prot_row)
        self.detail_box.append(info_grp)

        self.apps_nav.set_visible_child_name("detail")

    def _launch_app(self, info):
        try:
            info.launch([], None)
        except Exception as e:
            self.toast_overlay.add_toast(Adw.Toast.new(str(e)))

    def _confirm_uninstall(self, name, kind, pkg_name):
        dlg = Adw.MessageDialog(
            transient_for=self,
            heading=T("confirm_uninst", name=name),
            body=T("confirm_uninst_body", pkg=pkg_name)
        )
        dlg.add_response("cancel", T("cancel"))
        dlg.add_response("delete", T("uninstall"))
        dlg.set_response_appearance("delete", Adw.ResponseAppearance.DESTRUCTIVE)
        dlg.set_default_response("cancel")

        def on_resp(_d, resp):
            if resp == "delete":
                self._run_uninstall(name, kind, pkg_name)

        dlg.connect("response", on_resp)
        dlg.present()

    def _run_uninstall(self, name, kind, pkg_name):
        self.toast_overlay.add_toast(Adw.Toast.new(T("uninstalling", name=name)))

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
            self.toast_overlay.add_toast(Adw.Toast.new(T("uninst_ok", name=name)))
            self.apps_nav.set_visible_child_name("list")
            self._load_installed_apps()
        else:
            self.toast_overlay.add_toast(Adw.Toast.new(T("uninst_err", name=name)))

    def _clear_list(self):
        child = self.list_container.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self.list_container.remove(child)
            child = nxt
        self.apt_checks = {}
        self.fp_checks = {}

    def _append_log(self, text):
        GLib.idle_add(lambda: self.log_buf.insert(self.log_buf.get_end_iter(), text))

    def _selected_counts(self):
        sel_apt = [p for p, cb in self.apt_checks.items() if cb.get_active()]
        sel_fp = [p for p, cb in self.fp_checks.items() if cb.get_active()]
        tot = len(self.apt_checks) + len(self.fp_checks)
        return sel_apt, sel_fp, tot

    def _update_selection_ui(self):
        if self._bulk_toggling:
            return
        sel_apt, sel_fp, tot = self._selected_counts()
        sel = len(sel_apt) + len(sel_fp)
        if tot == 0:
            self.btn_select_all.set_visible(False)
            self.btn_update_sel.set_sensitive(False)
            self.btn_update_sel.set_label(T("update_selected_zero"))
            return
        is_updates_tab = self.stack.get_visible_child_name() == "updates"
        self.btn_select_all.set_visible(is_updates_tab)
        self.btn_select_all.set_label(T("deselect_all") if sel == tot else T("select_all"))
        self.btn_update_sel.set_sensitive(sel > 0 and not self.busy)
        self.btn_update_sel.set_label(T("update_selected", n=sel) if sel > 0 else T("update_selected_zero"))
        self.status_banner.set_subtitle(T("select_pkgs_hint", sel=sel, tot=tot))

    def toggle_select_all(self):
        sel_apt, sel_fp, tot = self._selected_counts()
        target = (len(sel_apt) + len(sel_fp)) < tot
        self._bulk_toggling = True
        try:
            for cb in self.apt_checks.values():
                cb.set_active(target)
            for cb in self.fp_checks.values():
                cb.set_active(target)
        finally:
            self._bulk_toggling = False
        self._update_selection_ui()

    def check_updates(self):
        if self.busy:
            return
        self.busy = True
        self.btn_refresh.set_sensitive(False)
        self.btn_update_sel.set_sensitive(False)
        self.btn_select_all.set_visible(False)
        self.spinner.start()
        self.status_banner.set_title(T("checking_updates"))
        self.status_banner.set_subtitle(T("checking_sub"))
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
                self._append_log(f"APT error: {e}\n")

            if shutil.which("flatpak"):
                try:
                    res = subprocess.run(
                        ["flatpak", "remote-ls", "--updates", "--columns=application,version"],
                        capture_output=True, text=True, check=False
                    )
                    for line in res.stdout.splitlines():
                        cols = line.strip().split("\t")
                        if cols and cols[0]:
                            fp_list.append((cols[0], "", cols[1] if len(cols) > 1 else ""))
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
            self.status_banner.set_title(T("all_up_to_date"))
            self.status_banner.set_subtitle(T("no_pending"))
            self.btn_update_sel.set_sensitive(False)
            self.btn_select_all.set_visible(False)
            status = Adw.StatusPage(
                icon_name="emblem-ok-symbolic",
                title=T("all_good"),
                description=T("all_good_desc")
            )
            self.list_container.append(status)
        else:
            self.status_banner.set_title(T("n_updates_avail", n=total))

            if apt_list:
                grp = Adw.PreferencesGroup(title=T("apt_group", n=len(apt_list)))
                for pkg, cur_v, new_v in apt_list:
                    sub = f"{cur_v} → {new_v}" if cur_v else new_v
                    row = Adw.ActionRow(title=GLib.markup_escape_text(pkg), subtitle=GLib.markup_escape_text(sub))
                    cb = Gtk.CheckButton(active=True, valign=Gtk.Align.CENTER)
                    cb.connect("toggled", lambda _c: self._update_selection_ui())
                    row.add_prefix(cb)
                    row.set_activatable_widget(cb)
                    self.apt_checks[pkg] = cb
                    grp.add(row)
                self.list_container.append(grp)

            if fp_list:
                grp_fp = Adw.PreferencesGroup(title=T("fp_group", n=len(fp_list)))
                for app_id, _c, new_v in fp_list:
                    row = Adw.ActionRow(title=GLib.markup_escape_text(app_id), subtitle=GLib.markup_escape_text(new_v))
                    cb = Gtk.CheckButton(active=True, valign=Gtk.Align.CENTER)
                    cb.connect("toggled", lambda _c: self._update_selection_ui())
                    row.add_prefix(cb)
                    row.set_activatable_widget(cb)
                    self.fp_checks[app_id] = cb
                    grp_fp.add(row)
                self.list_container.append(grp_fp)

            self._update_selection_ui()

    def install_selected(self):
        if self.busy:
            return
        sel_apt, sel_fp, _tot = self._selected_counts()
        sel_count = len(sel_apt) + len(sel_fp)
        if sel_count == 0:
            return

        self.busy = True
        self.btn_refresh.set_sensitive(False)
        self.btn_update_sel.set_sensitive(False)
        self.btn_select_all.set_sensitive(False)
        self.progress.set_visible(True)
        self.expander.set_visible(True)
        self.log_buf.set_text("")
        self.spinner.start()
        self.status_banner.set_title(T("updating_selected", n=sel_count))
        self.status_banner.set_subtitle(T("updating_sub"))

        def pulse():
            if self.busy:
                self.progress.pulse()
                return True
            return False

        GLib.timeout_add(140, pulse)

        def worker():
            ok = True
            if sel_apt:
                cmd = run_privileged(
                    ["env", "DEBIAN_FRONTEND=noninteractive", "apt-get", "install", "--only-upgrade", "-y"] + sel_apt
                )
                proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                for line in proc.stdout:
                    self._append_log(line)
                if proc.wait() != 0:
                    ok = False

            if sel_fp and shutil.which("flatpak"):
                proc = subprocess.Popen(["flatpak", "update", "-y"] + sel_fp, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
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
        self.btn_select_all.set_sensitive(True)
        if ok:
            self.toast_overlay.add_toast(Adw.Toast.new(T("upd_success")))
            self.check_updates()
        else:
            self._update_selection_ui()
            self.status_banner.set_title(T("upd_err"))
            self.status_banner.set_subtitle(T("upd_err_sub"))


class AppUpdaterApp(Adw.Application):
    def __init__(self, start_tab="updates"):
        GLib.set_prgname("org.zeravos.AppUpdater")
        GLib.set_application_name(T("app_upd_title"))
        super().__init__(application_id="org.zeravos.AppUpdater")
        self.start_tab = start_tab

    def do_activate(self):
        win = self.props.active_window
        if not win:
            Gtk.Window.set_default_icon_name("zeravos-app-updater")
            win = AppUpdaterWindow(self, start_tab=self.start_tab)
            win.set_icon_name("zeravos-app-updater")
        elif self.start_tab == "apps":
            win.stack.set_visible_child_name("apps")
        win.present()


if __name__ == "__main__":
    tab = "apps" if "--apps" in sys.argv else "updates"
    AppUpdaterApp(start_tab=tab).run(None)
