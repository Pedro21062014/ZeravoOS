#!/usr/bin/env python3
"""
ZeravoOS Appearance — Professional Desktop Customizer
Switch between macOS, Windows 11, and Ubuntu layouts with proper window controls,
theme-synced Dock/Taskbar, Brazil & Cupertino wallpapers, fonts, and animations.
"""
import os
import shutil
import subprocess
import sys
import gi

sys.path.insert(0, "/usr/local/lib/zeravos")
from i18n import T

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("Pango", "1.0")
from gi.repository import Gtk, Adw, Gio, Gdk, GLib, Pango


def gset(schema, key, val):
    subprocess.run(["gsettings", "set", schema, key, str(val)], check=False)


def gget(schema, key):
    res = subprocess.run(
        ["gsettings", "get", schema, key],
        capture_output=True, text=True, check=False
    )
    return res.stdout.strip().strip("'")


def _scan_dirs(paths, predicate):
    found = set()
    for base in paths:
        if not os.path.isdir(base):
            continue
        try:
            for entry in os.listdir(base):
                if entry.startswith("."):
                    continue
                full = os.path.join(base, entry)
                if os.path.isdir(full) and predicate(full, entry):
                    found.add(entry)
        except Exception:
            pass
    return sorted(found, key=lambda s: s.lower())


def scan_icon_themes():
    dirs = ["/usr/share/icons", os.path.expanduser("~/.local/share/icons"), os.path.expanduser("~/.icons")]
    return _scan_dirs(dirs, lambda p, n: os.path.isfile(os.path.join(p, "index.theme")) and n not in ("default", "hicolor", "locolor"))


def scan_cursor_themes():
    dirs = ["/usr/share/icons", os.path.expanduser("~/.local/share/icons"), os.path.expanduser("~/.icons")]
    return _scan_dirs(dirs, lambda p, _n: os.path.isdir(os.path.join(p, "cursors")))


def scan_gtk_themes():
    dirs = ["/usr/share/themes", os.path.expanduser("~/.local/share/themes"), os.path.expanduser("~/.themes")]
    return _scan_dirs(dirs, lambda p, _n: os.path.isdir(os.path.join(p, "gtk-3.0")) or os.path.isdir(os.path.join(p, "gtk-4.0")))


def scan_shell_themes():
    dirs = ["/usr/share/themes", os.path.expanduser("~/.local/share/themes"), os.path.expanduser("~/.themes")]
    return _scan_dirs(dirs, lambda p, _n: os.path.isdir(os.path.join(p, "gnome-shell")))


def scan_sound_themes():
    dirs = ["/usr/share/sounds", os.path.expanduser("~/.local/share/sounds")]
    return _scan_dirs(dirs, lambda p, _n: os.path.isfile(os.path.join(p, "index.theme")))


CSS = """
.layout-card {
    border-radius: 14px;
    padding: 16px 14px;
    border: 2px solid alpha(@borders, 0.45);
    background-color: alpha(@card_bg_color, 0.78);
    transition: all 140ms ease;
}
.layout-card:hover {
    border-color: alpha(#3584e4, 0.75);
}
.layout-card.active-card {
    border: 2px solid #3584e4;
    background-color: alpha(#3584e4, 0.14);
}
.wp-card {
    border-radius: 12px;
    padding: 6px;
    border: 2px solid transparent;
    background-color: alpha(@card_bg_color, 0.65);
}
.wp-card:hover {
    border-color: alpha(#3584e4, 0.7);
}
.wp-card.active-card {
    border: 2px solid #3584e4;
    background-color: alpha(#3584e4, 0.14);
}
.preview-badge {
    background-color: #0a84ff;
    color: #ffffff;
    font-size: 11px;
    font-weight: 700;
    padding: 2px 9px;
    border-radius: 999px;
    letter-spacing: 0.3px;
}
"""


class AppearanceWindow(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title=T("app_title"))
        self.set_icon_name("zeravos-appearance")
        self.set_default_size(840, 640)

        provider = Gtk.CssProvider()
        provider.load_from_string(CSS)
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        self.toast_overlay = Adw.ToastOverlay()
        self.set_content(self.toast_overlay)

        toolbar_view = Adw.ToolbarView()
        self.toast_overlay.set_child(toolbar_view)

        stack = Adw.ViewStack()
        switcher = Adw.ViewSwitcher(stack=stack, policy=Adw.ViewSwitcherPolicy.WIDE)

        header = Adw.HeaderBar()
        header.set_title_widget(switcher)
        toolbar_view.add_top_bar(header)
        toolbar_view.set_content(stack)

        p1 = stack.add_titled(self._build_layouts_page(), "layouts", T("tab_layouts"))
        p1.set_icon_name("view-grid-symbolic")

        p2 = stack.add_titled(self._build_wallpapers_page(), "wallpapers", T("tab_wallpapers"))
        p2.set_icon_name("preferences-desktop-wallpaper-symbolic")

        p3 = stack.add_titled(self._build_fonts_dock_page(), "fonts", T("tab_fonts_fx"))
        p3.set_icon_name("preferences-desktop-font-symbolic")

        p4 = stack.add_titled(self._build_windows_bar_page(), "windows", T("tab_windows_bar"))
        p4.set_icon_name("preferences-system-windows-symbolic")

        self._iface_settings = Gio.Settings.new("org.gnome.desktop.interface")
        self._iface_settings.connect("changed::color-scheme", lambda _s, _k: self._update_theme_buttons())
        self._update_theme_buttons()

    def _update_theme_buttons(self):
        if not hasattr(self, "btn_dark") or not hasattr(self, "btn_light"):
            return
        scheme = self._iface_settings.get_string("color-scheme") or "prefer-dark"
        is_dark = "dark" in scheme
        if is_dark:
            self.btn_dark.add_css_class("suggested-action")
            self.btn_light.remove_css_class("suggested-action")
        else:
            self.btn_light.add_css_class("suggested-action")
            self.btn_dark.remove_css_class("suggested-action")

    def _toast(self, msg):
        self.toast_overlay.add_toast(Adw.Toast.new(msg))

    def _sync_dock_theme(self, mode=None):
        """Keep the Dock / bottom taskbar color synced with the active system theme."""
        if mode is None:
            scheme = gget("org.gnome.desktop.interface", "color-scheme")
            mode = "dark" if "dark" in scheme else "light"
        d2d = "org.gnome.shell.extensions.dash2dock-lite"
        glass_on = gget("org.gnome.shell.extensions.zeravos-desktop", "liquid-glass") != "false"
        if mode == "dark":
            bg = "(0.06, 0.08, 0.12, 0.02)" if glass_on else "(0.10, 0.10, 0.13, 0.76)"
            border = "(1.0, 1.0, 1.0, 0.0)" if glass_on else "(1.0, 1.0, 1.0, 0.14)"
            gset(d2d, "background-color", bg)
            gset(d2d, "border-color", border)
            gset(d2d, "running-indicator-color", "(1.0, 1.0, 1.0, 0.92)")
        else:
            bg = "(0.96, 0.98, 1.00, 0.02)" if glass_on else "(0.94, 0.95, 0.97, 0.84)"
            border = "(1.0, 1.0, 1.0, 0.0)" if glass_on else "(0.0, 0.0, 0.0, 0.12)"
            gset(d2d, "background-color", bg)
            gset(d2d, "border-color", border)
            gset(d2d, "running-indicator-color", "(0.12, 0.12, 0.15, 0.90)")

    def _build_layouts_page(self):
        scroll = Gtk.ScrolledWindow()
        clamp = Adw.Clamp(maximum_size=680, margin_top=22, margin_bottom=24, margin_start=18, margin_end=18)
        scroll.set_child(clamp)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=22)
        clamp.set_child(root)

        lbl = Gtk.Label(label=T("sys_layout"), xalign=0)
        lbl.add_css_class("title-3")
        root.append(lbl)

        self.layout_buttons = {}
        grid = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12, homogeneous=True)
        root.append(grid)

        layouts = [
            ("macOS Cupertino", "Dock · Cupertino", "macos", "computer-symbolic"),
            ("Windows 11", "Taskbar · Bottom", "windows", "view-app-grid-symbolic"),
            ("ZeravoOS Classic", "Sidebar · Left", "ubuntu", "sidebar-show-symbolic"),
        ]

        for title, subtitle, lid, icon_name in layouts:
            btn = Gtk.Button()
            btn.add_css_class("flat")
            btn.add_css_class("layout-card")
            if lid == "macos":
                btn.add_css_class("active-card")

            vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, halign=Gtk.Align.CENTER)
            ico = Gtk.Image.new_from_icon_name(icon_name)
            ico.set_pixel_size(32)
            vbox.append(ico)

            t = Gtk.Label(label=title)
            t.add_css_class("heading")
            s = Gtk.Label(label=subtitle, justify=Gtk.Justification.CENTER)
            s.add_css_class("caption")
            s.add_css_class("dim-label")
            vbox.append(t)
            vbox.append(s)

            btn.set_child(vbox)
            btn.connect("clicked", lambda _b, l=lid, n=title: self.apply_layout(l, n))
            self.layout_buttons[lid] = btn
            grid.append(btn)

        mode_group = Adw.PreferencesGroup(
            title=T("sys_theme"),
            description=T("sys_theme_desc")
        )
        root.append(mode_group)

        mode_row = Adw.ActionRow(title=T("color_style"))
        mode_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10, valign=Gtk.Align.CENTER)

        self.btn_dark = Gtk.Button(label=T("dark_mode"))
        self.btn_dark.add_css_class("pill")
        self.btn_dark.connect("clicked", lambda _b: self.apply_theme("dark"))

        self.btn_light = Gtk.Button(label=T("light_mode"))
        self.btn_light.add_css_class("pill")
        self.btn_light.connect("clicked", lambda _b: self.apply_theme("light"))

        mode_box.append(self.btn_dark)
        mode_box.append(self.btn_light)
        mode_row.add_suffix(mode_box)
        mode_group.add(mode_row)

        zd_schema = "org.gnome.shell.extensions.zeravos-desktop"
        cur_menu_style = gget(zd_schema, "app-menu-style") or "overview"
        menu_style_row = Adw.ActionRow(
            title=T("app_menu_style"),
            subtitle=T("app_menu_style_sub"),
        )
        menu_style_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6, valign=Gtk.Align.CENTER)
        self.btn_menu_zorin = Gtk.ToggleButton(label=T("app_menu_zorin"), active=(cur_menu_style == "zorin-menu"))
        self.btn_menu_grid = Gtk.ToggleButton(
            label=T("app_menu_grid"),
            group=self.btn_menu_zorin,
            active=(cur_menu_style != "zorin-menu"),
        )
        self._updating_menu_ui = False

        def on_menu_style_toggled(_b):
            if self._updating_menu_ui:
                return
            val = "zorin-menu" if self.btn_menu_zorin.get_active() else "overview"
            gset(zd_schema, "app-menu-style", val)

        self.btn_menu_zorin.connect("toggled", on_menu_style_toggled)
        menu_style_box.append(self.btn_menu_zorin)
        menu_style_box.append(self.btn_menu_grid)
        menu_style_row.add_suffix(menu_style_box)
        mode_group.add(menu_style_row)

        self.menubar_row = Adw.SwitchRow(
            title=T("macos_menubar"),
            subtitle=T("macos_menubar_sub"),
        )
        self.menubar_row.set_active(gget(zd_schema, "macos-menubar") != "false")
        self.menubar_row.connect("notify::active", lambda r, _p: (
            None if self._updating_menu_ui else gset(zd_schema, "macos-menubar", "true" if r.get_active() else "false")
        ))
        mode_group.add(self.menubar_row)

        # Advanced Themes (unified from GNOME Tweaks)
        themes_group = Adw.PreferencesGroup(title=T("themes_adv_grp"))
        root.append(themes_group)

        def add_theme_combo(title, items, schema, key, on_extra=None):
            cur = gget(schema, key)
            opts = list(items)
            if cur and cur not in opts:
                opts.insert(0, cur)
            if not opts:
                return
            row = Adw.ComboRow(title=title)
            row.set_model(Gtk.StringList.new(opts))
            if cur in opts:
                row.set_selected(opts.index(cur))
            def on_sel(r, _p):
                idx = r.get_selected()
                if 0 <= idx < len(opts):
                    val = opts[idx]
                    gset(schema, key, val)
                    if on_extra:
                        on_extra(val)
            row.connect("notify::selected", on_sel)
            themes_group.add(row)

        add_theme_combo(T("theme_icons"), scan_icon_themes(), "org.gnome.desktop.interface", "icon-theme")
        add_theme_combo(T("theme_cursor"), scan_cursor_themes(), "org.gnome.desktop.interface", "cursor-theme")
        add_theme_combo(T("theme_gtk"), scan_gtk_themes(), "org.gnome.desktop.interface", "gtk-theme")
        add_theme_combo(T("theme_shell"), scan_shell_themes(), "org.gnome.shell.extensions.user-theme", "name")
        add_theme_combo(T("theme_sound"), scan_sound_themes(), "org.gnome.desktop.sound", "theme-name")

        shortcuts_group = Adw.PreferencesGroup(
            title=T("kb_shortcuts"),
            description=T("kb_desc")
        )
        root.append(shortcuts_group)

        self.sync_shortcuts_row = Adw.SwitchRow(
            title=T("kb_sync"),
            subtitle=T("kb_sync_sub")
        )
        self.sync_shortcuts_row.set_active(True)
        shortcuts_group.add(self.sync_shortcuts_row)

        sc_row = Adw.ActionRow(
            title=T("kb_active"),
            subtitle=T("kb_active_sub")
        )
        sc_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, valign=Gtk.Align.CENTER)
        self.shortcut_buttons = {}
        for pid, plbl in [("windows", "Windows"), ("macos", "macOS"), ("linux", "Linux")]:
            b = Gtk.Button(label=plbl)
            b.add_css_class("pill")
            b.connect("clicked", lambda _b, p=pid, n=plbl: self.apply_shortcuts(p, n, manual=True))
            self.shortcut_buttons[pid] = b
            sc_box.append(b)
        sc_row.add_suffix(sc_box)
        shortcuts_group.add(sc_row)
        self._refresh_shortcut_buttons()

        return scroll

    def _build_wallpapers_page(self):
        scroll = Gtk.ScrolledWindow()
        clamp = Adw.Clamp(maximum_size=720, margin_top=22, margin_bottom=24, margin_start=18, margin_end=18)
        scroll.set_child(clamp)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        clamp.set_child(root)

        top_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        lbl = Gtk.Label(label="Papéis de Parede ZeravoOS & Brasil", xalign=0, hexpand=True)
        lbl.add_css_class("title-3")
        top_box.append(lbl)

        custom_btn = Gtk.Button(label="Escolher imagem...")
        custom_btn.add_css_class("pill")
        custom_btn.connect("clicked", self.pick_custom_wallpaper)
        top_box.append(custom_btn)
        root.append(top_box)

        flow = Gtk.FlowBox(
            selection_mode=Gtk.SelectionMode.NONE,
            max_children_per_line=3,
            min_children_per_line=2,
            row_spacing=12,
            column_spacing=12,
            homogeneous=True,
        )
        root.append(flow)

        self.wp_buttons = {}
        wallpapers = [
            ("Cupertino Waves (Padrão)", "/usr/share/backgrounds/zeravos/zeravos-cupertino.jpg"),
            ("ZeravoOS Edition", "/usr/share/backgrounds/zeravos/zeravos-brand.jpg"),
            ("Cristo Redentor — Rio", "/usr/share/backgrounds/zeravos/zeravos-cristo-redentor.jpg"),
            ("Cataratas do Iguaçu", "/usr/share/backgrounds/zeravos/zeravos-cataratas-iguacu.jpg"),
            ("Lençóis Maranhenses", "/usr/share/backgrounds/zeravos/zeravos-lencois-maranhenses.jpg"),
            ("Cupertino Peaks", "/usr/share/backgrounds/zeravos/zeravos-peaks.jpg"),
        ]

        for idx, (name, path) in enumerate(wallpapers):
            btn = Gtk.Button()
            btn.add_css_class("flat")
            btn.add_css_class("wp-card")
            if idx == 0:
                btn.add_css_class("active-card")

            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
            pic = Gtk.Picture.new_for_filename(path) if os.path.exists(path) else Gtk.Picture()
            pic.set_content_fit(Gtk.ContentFit.COVER)
            pic.set_size_request(196, 110)
            pic.set_can_shrink(True)
            box.append(pic)

            cap = Gtk.Label(label=name)
            cap.add_css_class("caption")
            box.append(cap)
            btn.set_child(box)
            btn.connect("clicked", lambda _b, p=path, n=name: self.apply_wallpaper(p, n))
            self.wp_buttons[path] = btn
            flow.append(btn)

        return scroll

    def _build_fonts_dock_page(self):
        scroll = Gtk.ScrolledWindow()
        clamp = Adw.Clamp(maximum_size=680, margin_top=22, margin_bottom=24, margin_start=18, margin_end=18)
        scroll.set_child(clamp)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=20)
        clamp.set_child(root)

        font_group = Adw.PreferencesGroup(title=T("fonts_scale"))
        root.append(font_group)

        def add_font_row(title, schema, key, fallback):
            cur = gget(schema, key) or fallback
            row = Adw.ActionRow(title=title)
            dlg = Gtk.FontDialog()
            btn = Gtk.FontDialogButton(dialog=dlg, valign=Gtk.Align.CENTER)
            try:
                btn.set_font_desc(Pango.FontDescription.from_string(cur))
            except Exception:
                pass

            def on_font_changed(b, _p):
                fd = b.get_font_desc()
                if fd:
                    gset(schema, key, fd.to_string())

            btn.connect("notify::font-desc", on_font_changed)
            row.add_suffix(btn)
            font_group.add(row)

        add_font_row(T("font_ui"), "org.gnome.desktop.interface", "font-name", "Inter 10")
        add_font_row(T("font_doc"), "org.gnome.desktop.interface", "document-font-name", "Inter 10")
        add_font_row(T("font_mono"), "org.gnome.desktop.interface", "monospace-font-name", "JetBrains Mono 10")
        add_font_row(T("font_titlebar"), "org.gnome.desktop.wm.preferences", "titlebar-font", "Inter SemiBold 10")

        hint_vals = [("full", "Full"), ("medium", "Medium"), ("slight", "Slight"), ("none", "None")]
        cur_hint = gget("org.gnome.desktop.interface", "font-hinting") or "slight"
        hint_row = Adw.ComboRow(title=T("font_hinting"))
        hint_row.set_model(Gtk.StringList.new([lbl for _, lbl in hint_vals]))
        for i, (k, _) in enumerate(hint_vals):
            if k == cur_hint:
                hint_row.set_selected(i)
                break
        hint_row.connect("notify::selected", lambda r, _p: gset(
            "org.gnome.desktop.interface", "font-hinting", hint_vals[r.get_selected()][0]
        ))
        font_group.add(hint_row)

        aa_vals = [("rgba", "Subpixel (LCD)"), ("grayscale", "Grayscale"), ("none", "None")]
        cur_aa = gget("org.gnome.desktop.interface", "font-antialiasing") or "grayscale"
        aa_row = Adw.ComboRow(title=T("font_aa"))
        aa_row.set_model(Gtk.StringList.new([lbl for _, lbl in aa_vals]))
        for i, (k, _) in enumerate(aa_vals):
            if k == cur_aa:
                aa_row.set_selected(i)
                break
        aa_row.connect("notify::selected", lambda r, _p: gset(
            "org.gnome.desktop.interface", "font-antialiasing", aa_vals[r.get_selected()][0]
        ))
        font_group.add(aa_row)

        scale_row = Adw.ActionRow(title=T("text_scale"))
        scale_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6, valign=Gtk.Align.CENTER)
        for lbl, val in [("90%", "0.9"), ("100%", "1.0"), ("115%", "1.15"), ("125%", "1.25")]:
            b = Gtk.Button(label=lbl)
            b.connect("clicked", lambda _b, v=val: gset("org.gnome.desktop.interface", "text-scaling-factor", v))
            scale_box.append(b)
        scale_row.add_suffix(scale_box)
        font_group.add(scale_row)

        dock_group = Adw.PreferencesGroup(title=T("dock_anim_grp"))
        root.append(dock_group)

        d2d_schema = "org.gnome.shell.extensions.dash2dock-lite"
        shell_settings = Gio.Settings.new("org.gnome.shell")
        enabled_exts = set(shell_settings.get_strv("enabled-extensions") or [])

        try:
            cur_mag = float(gget(d2d_schema, "animation-magnify") or "0.45")
        except Exception:
            cur_mag = 0.45
        cur_anim = gget(d2d_schema, "animate-icons") == "true" and cur_mag > 0.0
        cur_trash = gget(d2d_schema, "trash-icon") != "false"
        lamp_uuid = "compiz-alike-magic-lamp-effect@hermes83.github.com"

        mag_row = Adw.ActionRow(title=T("dock_mag"))
        self.mag_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0.0, 0.8, 0.05)
        self.mag_scale.set_size_request(210, -1)
        self.mag_scale.set_value(cur_mag)
        self.mag_scale.set_draw_value(True)
        self._updating_dock_ui = False

        def on_mag_changed(s):
            if self._updating_dock_ui:
                return
            v = round(s.get_value(), 2)
            gset(d2d_schema, "animation-magnify", v)
            if v > 0:
                gset(d2d_schema, "animate-icons", "true")
                gset(d2d_schema, "animate-icons-unmute", "true")

        self.mag_scale.connect("value-changed", on_mag_changed)
        mag_row.add_suffix(self.mag_scale)
        dock_group.add(mag_row)

        self.hover_row = Adw.SwitchRow(title=T("dock_macos_anim"))
        self.hover_row.set_active(cur_anim)

        def on_hover_toggled(r, _p):
            if self._updating_dock_ui:
                return
            on = r.get_active()
            self._updating_dock_ui = True
            try:
                if on:
                    mag_v = round(self.mag_scale.get_value(), 2)
                    if mag_v <= 0.0:
                        mag_v = 0.45
                        self.mag_scale.set_value(mag_v)
                    gset(d2d_schema, "animate-icons", "true")
                    gset(d2d_schema, "animate-icons-unmute", "true")
                    gset(d2d_schema, "open-app-animation", "true")
                    gset(d2d_schema, "animation-magnify", mag_v)
                    gset(d2d_schema, "animation-rise", "0.35")
                else:
                    self.mag_scale.set_value(0.0)
                    gset(d2d_schema, "animate-icons", "false")
                    gset(d2d_schema, "animate-icons-unmute", "false")
                    gset(d2d_schema, "open-app-animation", "false")
                    gset(d2d_schema, "animation-magnify", "0.0")
                    gset(d2d_schema, "animation-rise", "0.0")
            finally:
                self._updating_dock_ui = False

        self.hover_row.connect("notify::active", on_hover_toggled)
        dock_group.add(self.hover_row)

        anim_row = Adw.SwitchRow(title=T("magic_lamp"))
        anim_row.set_active(lamp_uuid in enabled_exts)
        anim_row.connect("notify::active", lambda r, _p: self._toggle_extension(
            lamp_uuid, r.get_active(), "Magic Lamp"
        ))
        dock_group.add(anim_row)

        trash_row = Adw.SwitchRow(title=T("show_trash"))
        trash_row.set_active(cur_trash)
        trash_row.connect("notify::active", lambda r, _p: gset(
            d2d_schema, "trash-icon", "true" if r.get_active() else "false"
        ))
        dock_group.add(trash_row)

        effects_group = Adw.PreferencesGroup(title=T("fx_3d_grp"))
        root.append(effects_group)

        # Liquid Glass toggle with blue "Preview" badge
        zd_schema = "org.gnome.shell.extensions.zeravos-desktop"
        cur_glass = gget(zd_schema, "liquid-glass") != "false"
        try:
            cur_transp = float(gget(zd_schema, "liquid-glass-transparency") or "0.72")
        except Exception:
            cur_transp = 0.72
        cur_transp = max(0.10, min(0.95, cur_transp))

        lg_row = Adw.ActionRow(
            title=T("liquid_glass"),
            subtitle=T("liquid_glass_sub"),
        )
        preview_badge = Gtk.Label(label=T("preview_badge"), valign=Gtk.Align.CENTER)
        preview_badge.add_css_class("preview-badge")
        lg_switch = Gtk.Switch(active=cur_glass, valign=Gtk.Align.CENTER)

        # Liquid Glass Transparency slider (live)
        lg_transp_row = Adw.ActionRow(
            title=T("liquid_glass_transp"),
            subtitle=T("liquid_glass_transp_sub"),
        )
        lg_transp_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, valign=Gtk.Align.CENTER)
        lg_transp_lbl = Gtk.Label(label=f"{int(round(cur_transp * 100))}%", width_chars=4)
        lg_transp_lbl.add_css_class("dim-label")
        lg_transp_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0.10, 0.95, 0.01)
        lg_transp_scale.set_size_request(190, -1)
        lg_transp_scale.set_value(cur_transp)
        lg_transp_scale.set_draw_value(False)

        def on_transp_changed(s):
            v = round(s.get_value(), 2)
            lg_transp_lbl.set_label(f"{int(round(v * 100))}%")
            gset(zd_schema, "liquid-glass-transparency", v)

        lg_transp_scale.connect("value-changed", on_transp_changed)
        lg_transp_box.append(lg_transp_scale)
        lg_transp_box.append(lg_transp_lbl)
        lg_transp_row.add_suffix(lg_transp_box)
        lg_transp_row.set_sensitive(cur_glass)

        def on_lg_toggled(sw, _p):
            active = sw.get_active()
            gset(zd_schema, "liquid-glass", "true" if active else "false")
            lg_transp_row.set_sensitive(active)
            self._sync_dock_theme()
            self._toast(f"Liquid Glass {'ativado' if active else 'desativado'}")

        lg_switch.connect("notify::active", on_lg_toggled)
        lg_row.add_suffix(preview_badge)
        lg_row.add_suffix(lg_switch)
        lg_row.set_activatable_widget(lg_switch)
        effects_group.add(lg_row)
        effects_group.add(lg_transp_row)

        cube_uuid = "desktop-cube@schneegans.github.com"
        cube_row = Adw.SwitchRow(title=T("cube_3d"))
        cube_row.set_active(cube_uuid in enabled_exts)
        cube_row.connect("notify::active", lambda r, _p: self._toggle_extension(
            cube_uuid, r.get_active(), "3D Cube"
        ))
        effects_group.add(cube_row)

        wobbly_uuid = "compiz-windows-effect@hermes83.github.com"
        wobbly_row = Adw.SwitchRow(title=T("wobbly_win"))
        wobbly_row.set_active(wobbly_uuid in enabled_exts)
        wobbly_row.connect("notify::active", lambda r, _p: self._toggle_extension(
            wobbly_uuid, r.get_active(), "Janelas Gelatina"
        ))
        effects_group.add(wobbly_row)

        return scroll

    def _build_windows_bar_page(self):
        scroll = Gtk.ScrolledWindow()
        clamp = Adw.Clamp(maximum_size=680, margin_top=22, margin_bottom=24, margin_start=18, margin_end=18)
        scroll.set_child(clamp)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=20)
        clamp.set_child(root)

        def add_bool_row(group, title, schema, key, default=False):
            raw = gget(schema, key)
            cur = (raw == "true") if raw in ("true", "false") else default
            row = Adw.SwitchRow(title=title)
            row.set_active(cur)
            row.connect("notify::active", lambda r, _p: gset(schema, key, "true" if r.get_active() else "false"))
            group.add(row)
            return row

        # 1. Window Titlebars (from GNOME Tweaks)
        tb_group = Adw.PreferencesGroup(title=T("win_bar_grp"))
        root.append(tb_group)

        wm = "org.gnome.desktop.wm.preferences"
        cur_btn_layout = gget(wm, "button-layout") or "close,minimize,maximize:"
        is_left = cur_btn_layout.endswith(":")
        has_max = "maximize" in cur_btn_layout
        has_min = "minimize" in cur_btn_layout

        side_row = Adw.ActionRow(title=T("win_btn_side"))
        side_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6, valign=Gtk.Align.CENTER)
        btn_left = Gtk.ToggleButton(label="Esquerda (macOS)", active=is_left)
        btn_right = Gtk.ToggleButton(label="Direita (Windows)", group=btn_left, active=not is_left)
        side_box.append(btn_left)
        side_box.append(btn_right)
        side_row.add_suffix(side_box)
        tb_group.add(side_row)

        max_row = Adw.SwitchRow(title=T("win_btn_max"))
        max_row.set_active(has_max)
        tb_group.add(max_row)

        min_row = Adw.SwitchRow(title=T("win_btn_min"))
        min_row.set_active(has_min)
        tb_group.add(min_row)

        def update_btn_layout(*_args):
            if btn_left.get_active():
                parts = ["close"]
                if min_row.get_active():
                    parts.append("minimize")
                if max_row.get_active():
                    parts.append("maximize")
                gset(wm, "button-layout", ",".join(parts) + ":")
            else:
                parts = []
                if min_row.get_active():
                    parts.append("minimize")
                if max_row.get_active():
                    parts.append("maximize")
                parts.append("close")
                gset(wm, "button-layout", ":" + ",".join(parts))

        btn_left.connect("toggled", update_btn_layout)
        max_row.connect("notify::active", update_btn_layout)
        min_row.connect("notify::active", update_btn_layout)

        # 2. Window Behavior
        behav_group = Adw.PreferencesGroup(title=T("win_behav_grp"))
        root.append(behav_group)
        add_bool_row(behav_group, T("win_center"), "org.gnome.mutter", "center-new-windows", True)
        add_bool_row(behav_group, T("win_modal"), "org.gnome.mutter", "attach-modal-dialogs", True)

        dbl_opts = [("toggle-maximize", "Maximizar"), ("minimize", "Minimizar"), ("none", "Nenhuma")]
        cur_dbl = gget(wm, "action-double-click-titlebar") or "toggle-maximize"
        dbl_row = Adw.ComboRow(title=T("win_dblclick"))
        dbl_row.set_model(Gtk.StringList.new([lbl for _, lbl in dbl_opts]))
        for i, (k, _) in enumerate(dbl_opts):
            if k == cur_dbl:
                dbl_row.set_selected(i)
                break
        dbl_row.connect("notify::selected", lambda r, _p: gset(
            wm, "action-double-click-titlebar", dbl_opts[r.get_selected()][0]
        ))
        behav_group.add(dbl_row)

        foc_opts = [("click", "Clique para focar"), ("sloppy", "Focar ao passar o mouse"), ("mouse", "Foco estrito no mouse")]
        cur_foc = gget(wm, "focus-mode") or "click"
        foc_row = Adw.ComboRow(title=T("win_focus"))
        foc_row.set_model(Gtk.StringList.new([lbl for _, lbl in foc_opts]))
        for i, (k, _) in enumerate(foc_opts):
            if k == cur_foc:
                foc_row.set_selected(i)
                break
        foc_row.connect("notify::selected", lambda r, _p: gset(
            wm, "focus-mode", foc_opts[r.get_selected()][0]
        ))
        behav_group.add(foc_row)

        # 3. Top Bar & Clock
        topbar_group = Adw.PreferencesGroup(title=T("topbar_grp"))
        root.append(topbar_group)
        iface = "org.gnome.desktop.interface"
        add_bool_row(topbar_group, T("tb_battery"), iface, "show-battery-percentage", True)
        add_bool_row(topbar_group, T("tb_weekday"), iface, "clock-show-weekday", False)
        add_bool_row(topbar_group, T("tb_date"), iface, "clock-show-date", True)
        add_bool_row(topbar_group, T("tb_seconds"), iface, "clock-show-seconds", False)
        add_bool_row(topbar_group, T("tb_weeknum"), "org.gnome.desktop.calendar", "show-weekdate", False)

        # 4. Mouse & Touchpad
        mouse_group = Adw.PreferencesGroup(title=T("mouse_grp"))
        root.append(mouse_group)
        add_bool_row(mouse_group, T("touchpad_dwt"), "org.gnome.desktop.peripherals.touchpad", "disable-while-typing", True)
        add_bool_row(mouse_group, T("middle_paste"), iface, "gtk-enable-primary-paste", True)

        return scroll

    def _toggle_extension(self, uuid, active, label):
        action = "enable" if active else "disable"
        subprocess.run(["gnome-extensions", action, uuid], check=False)
        self._toast(f"{label} {'ativado' if active else 'desativado'}")

    def apply_layout(self, layout, label):
        d2d = "org.gnome.shell.extensions.dash2dock-lite"
        wm = "org.gnome.desktop.wm.preferences"

        for lid, btn in self.layout_buttons.items():
            if lid == layout:
                btn.add_css_class("active-card")
            else:
                btn.remove_css_class("active-card")

        # Ensure only dash2dock-lite is active (never two docks at once)
        subprocess.run(["gnome-extensions", "disable", "ubuntu-dock@ubuntu.com"], check=False)
        subprocess.run(["gnome-extensions", "enable", "dash2dock-lite@icedman.github.com"], check=False)

        zd = "org.gnome.shell.extensions.zeravos-desktop"
        if layout == "macos":
            gset(d2d, "dock-location", "0")
            gset(d2d, "panel-mode", "false")
            gset(d2d, "apps-icon-front", "false")
            gset(d2d, "animate-icons", "true")
            gset(d2d, "animate-icons-unmute", "true")
            gset(d2d, "open-app-animation", "true")
            gset(d2d, "animation-magnify", "0.45")
            gset(d2d, "animation-rise", "0.35")
            gset(wm, "button-layout", "close,minimize,maximize:")
            gset(zd, "macos-menubar", "true")
            gset(zd, "app-menu-style", "overview")
        elif layout == "windows":
            gset(d2d, "dock-location", "0")
            gset(d2d, "panel-mode", "true")
            gset(d2d, "apps-icon-front", "true")
            gset(d2d, "animate-icons", "false")
            gset(d2d, "animate-icons-unmute", "false")
            gset(d2d, "open-app-animation", "false")
            gset(d2d, "animation-magnify", "0.0")
            gset(d2d, "animation-rise", "0.0")
            gset(wm, "button-layout", ":minimize,maximize,close")
            gset(zd, "macos-menubar", "false")
            gset(zd, "app-menu-style", "zorin-menu")
        elif layout == "ubuntu":
            gset(d2d, "dock-location", "1")
            gset(d2d, "panel-mode", "true")
            gset(d2d, "apps-icon-front", "false")
            gset(d2d, "animate-icons", "false")
            gset(d2d, "animate-icons-unmute", "false")
            gset(d2d, "open-app-animation", "false")
            gset(d2d, "animation-magnify", "0.0")
            gset(d2d, "animation-rise", "0.0")
            gset(wm, "button-layout", ":minimize,maximize,close")
            gset(zd, "macos-menubar", "false")
            gset(zd, "app-menu-style", "overview")

        if hasattr(self, "menubar_row") and hasattr(self, "btn_menu_zorin"):
            self._updating_menu_ui = True
            try:
                self.menubar_row.set_active(layout == "macos")
                if layout == "windows":
                    self.btn_menu_zorin.set_active(True)
                else:
                    self.btn_menu_grid.set_active(True)
            finally:
                self._updating_menu_ui = False

        self._sync_dock_theme()
        if hasattr(self, "sync_shortcuts_row") and self.sync_shortcuts_row.get_active():
            sc_map = {"windows": ("windows", "Windows"), "macos": ("macos", "macOS"), "ubuntu": ("linux", "Linux")}
            sp, sn = sc_map.get(layout, ("macos", "macOS"))
            self.apply_shortcuts(sp, sn, manual=False)
        self._toast(f"Layout aplicado: {label}")

    def _refresh_shortcut_buttons(self):
        if not hasattr(self, "shortcut_buttons"):
            return
        cur = "macos"
        pfile = os.path.expanduser("~/.config/zeravos-shortcut-profile")
        if os.path.exists(pfile):
            try:
                cur = open(pfile, encoding="utf-8").read().strip().lower()
            except Exception:
                pass
        for pid, btn in self.shortcut_buttons.items():
            if pid == cur:
                btn.add_css_class("suggested-action")
            else:
                btn.remove_css_class("suggested-action")

    def apply_shortcuts(self, profile, label, manual=True):
        if shutil.which("zeravos-shortcuts"):
            subprocess.run(["zeravos-shortcuts", profile], check=False)
        else:
            subprocess.run(["/usr/local/bin/zeravos-shortcuts", profile], check=False)
        self._refresh_shortcut_buttons()
        if manual:
            self._toast(f"Atalhos aplicados: {label}")

    def apply_theme(self, mode):
        theme = "WhiteSur-Dark" if mode == "dark" else "WhiteSur-Light"
        icons = "Papirus-Dark" if mode == "dark" else "Papirus-Light"
        scheme = "prefer-dark" if mode == "dark" else "default"
        gset("org.gnome.desktop.interface", "color-scheme", scheme)
        gset("org.gnome.desktop.interface", "gtk-theme", theme)
        gset("org.gnome.desktop.interface", "icon-theme", icons)
        gset("org.gnome.shell.extensions.user-theme", "name", theme)
        self._sync_dock_theme(mode)

        src_gtk4 = f"/usr/share/themes/{theme}/gtk-4.0"
        dst_gtk4 = os.path.expanduser("~/.config/gtk-4.0")
        if os.path.isdir(src_gtk4):
            os.makedirs(dst_gtk4, exist_ok=True)
            for f in os.listdir(src_gtk4):
                s = os.path.join(src_gtk4, f)
                d = os.path.join(dst_gtk4, f)
                if os.path.isdir(s):
                    shutil.copytree(s, d, dirs_exist_ok=True)
                else:
                    shutil.copy2(s, d)
        self._toast("Modo Escuro aplicado" if mode == "dark" else "Modo Claro aplicado")

    def apply_wallpaper(self, path, name="Personalizado"):
        for p, btn in self.wp_buttons.items():
            if p == path:
                btn.add_css_class("active-card")
            else:
                btn.remove_css_class("active-card")
        uri = f"file://{path}"
        gset("org.gnome.desktop.background", "picture-uri", uri)
        gset("org.gnome.desktop.background", "picture-uri-dark", uri)
        gset("org.gnome.desktop.screensaver", "picture-uri", uri)
        self._toast(f"Wallpaper aplicado: {name}")

    def pick_custom_wallpaper(self, _btn):
        dialog = Gtk.FileDialog(title="Escolher Papel de Parede")
        flt = Gtk.FileFilter()
        flt.set_name("Imagens")
        flt.add_mime_type("image/jpeg")
        flt.add_mime_type("image/png")
        flt.add_mime_type("image/webp")
        filters = Gio.ListStore.new(Gtk.FileFilter)
        filters.append(flt)
        dialog.set_filters(filters)

        def on_done(dlg, res):
            try:
                f = dlg.open_finish(res)
                if f:
                    self.apply_wallpaper(f.get_path(), os.path.basename(f.get_path()))
            except Exception:
                pass

        dialog.open(self, None, on_done)


class AppearanceApp(Adw.Application):
    def __init__(self):
        GLib.set_prgname("org.zeravos.Appearance")
        GLib.set_application_name(T("app_title"))
        super().__init__(application_id="org.zeravos.Appearance", flags=Gio.ApplicationFlags.FLAGS_NONE)

    def do_activate(self):
        win = self.props.active_window
        if not win:
            Gtk.Window.set_default_icon_name("zeravos-appearance")
            win = AppearanceWindow(self)
            win.set_icon_name("zeravos-appearance")
        win.present()


if __name__ == "__main__":
    app = AppearanceApp()
    app.run(None)
