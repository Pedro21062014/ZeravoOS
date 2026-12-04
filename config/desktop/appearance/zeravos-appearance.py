#!/usr/bin/env python3
"""
ZeravoOS Appearance — Professional Desktop Customizer
Switch between macOS, Windows 11, and Ubuntu layouts with proper window controls,
theme-synced Dock/Taskbar, Brazil & Cupertino wallpapers, fonts, and animations.
"""
import os
import shutil
import subprocess
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, Gio, Gdk


def gset(schema, key, val):
    subprocess.run(["gsettings", "set", schema, key, str(val)], check=False)


def gget(schema, key):
    res = subprocess.run(
        ["gsettings", "get", schema, key],
        capture_output=True, text=True, check=False
    )
    return res.stdout.strip().strip("'")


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
"""


class AppearanceWindow(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Appearance")
        self.set_icon_name("zeravos-appearance")
        self.set_default_size(760, 600)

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

        p1 = stack.add_titled(self._build_layouts_page(), "layouts", "Layouts & Tema")
        p1.set_icon_name("view-grid-symbolic")

        p2 = stack.add_titled(self._build_wallpapers_page(), "wallpapers", "Wallpapers")
        p2.set_icon_name("preferences-desktop-wallpaper-symbolic")

        p3 = stack.add_titled(self._build_fonts_dock_page(), "fonts", "Fontes & Efeitos")
        p3.set_icon_name("preferences-desktop-font-symbolic")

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
        if mode == "dark":
            gset(d2d, "background-color", "(0.10, 0.10, 0.13, 0.76)")
            gset(d2d, "border-color", "(1.0, 1.0, 1.0, 0.14)")
            gset(d2d, "running-indicator-color", "(1.0, 1.0, 1.0, 0.92)")
        else:
            gset(d2d, "background-color", "(0.94, 0.95, 0.97, 0.84)")
            gset(d2d, "border-color", "(0.0, 0.0, 0.0, 0.12)")
            gset(d2d, "running-indicator-color", "(0.12, 0.12, 0.15, 0.90)")

    def _build_layouts_page(self):
        scroll = Gtk.ScrolledWindow()
        clamp = Adw.Clamp(maximum_size=680, margin_top=22, margin_bottom=24, margin_start=18, margin_end=18)
        scroll.set_child(clamp)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=22)
        clamp.set_child(root)

        lbl = Gtk.Label(label="Layout do Sistema", xalign=0)
        lbl.add_css_class("title-3")
        root.append(lbl)

        self.layout_buttons = {}
        grid = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12, homogeneous=True)
        root.append(grid)

        layouts = [
            ("macOS Cupertino", "Dock flutuante animado\nBotões à esquerda", "macos", "computer-symbolic"),
            ("Windows 11", "Barra inferior completa\nBotões à direita", "windows", "view-app-grid-symbolic"),
            ("ZeravoOS Classic", "Dock lateral esquerda\nBotões à direita", "ubuntu", "sidebar-show-symbolic"),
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
            title="Tema do Sistema",
            description="Janelas, barra superior, Dock e barra inferior acompanham automaticamente o tema"
        )
        root.append(mode_group)

        mode_row = Adw.ActionRow(title="Estilo de Cor")
        mode_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10, valign=Gtk.Align.CENTER)

        self.btn_dark = Gtk.Button(label="Modo Escuro (Dark)")
        self.btn_dark.add_css_class("pill")
        self.btn_dark.connect("clicked", lambda _b: self.apply_theme("dark"))

        self.btn_light = Gtk.Button(label="Modo Claro (Light)")
        self.btn_light.add_css_class("pill")
        self.btn_light.connect("clicked", lambda _b: self.apply_theme("light"))

        mode_box.append(self.btn_dark)
        mode_box.append(self.btn_light)
        mode_row.add_suffix(mode_box)
        mode_group.add(mode_row)

        shortcuts_group = Adw.PreferencesGroup(
            title="Atalhos de Teclado",
            description="Alterne entre atalhos do Windows (Win+V, Win+E, Win+D, Win+Shift+S), macOS ou Linux — juntos ou separados do layout"
        )
        root.append(shortcuts_group)

        self.sync_shortcuts_row = Adw.SwitchRow(
            title="Acompanhar o Layout automaticamente",
            subtitle="Ao trocar o visual acima, aplica os atalhos correspondentes (desative para misturar)"
        )
        self.sync_shortcuts_row.set_active(True)
        shortcuts_group.add(self.sync_shortcuts_row)

        sc_row = Adw.ActionRow(
            title="Perfil de Atalhos Ativo",
            subtitle="Win+V (Windows) ou Super+Shift+V (macOS/Linux) abre o Histórico de Cópias"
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

        font_group = Adw.PreferencesGroup(
            title="Fontes & Escala",
            description="Tipografia da interface, terminal e fator de escala"
        )
        root.append(font_group)

        iface_fonts = ["Inter 10", "Inter 11", "Ubuntu 10", "Cantarell 10", "DejaVu Sans 10"]
        iface_row = Adw.ComboRow(title="Fonte da Interface")
        iface_row.set_model(Gtk.StringList.new(iface_fonts))
        iface_row.connect("notify::selected", lambda r, _p: gset(
            "org.gnome.desktop.interface", "font-name", iface_fonts[r.get_selected()]
        ))
        font_group.add(iface_row)

        mono_fonts = ["JetBrains Mono 10", "JetBrains Mono 11", "Ubuntu Mono 11", "DejaVu Sans Mono 10"]
        mono_row = Adw.ComboRow(title="Fonte Monospace (Terminal)")
        mono_row.set_model(Gtk.StringList.new(mono_fonts))
        mono_row.connect("notify::selected", lambda r, _p: gset(
            "org.gnome.desktop.interface", "monospace-font-name", mono_fonts[r.get_selected()]
        ))
        font_group.add(mono_row)

        scale_row = Adw.ActionRow(title="Escala de Texto")
        scale_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6, valign=Gtk.Align.CENTER)
        for lbl, val in [("90%", "0.9"), ("100%", "1.0"), ("115%", "1.15"), ("125%", "1.25")]:
            b = Gtk.Button(label=lbl)
            b.connect("clicked", lambda _b, v=val: gset("org.gnome.desktop.interface", "text-scaling-factor", v))
            scale_box.append(b)
        scale_row.add_suffix(scale_box)
        font_group.add(scale_row)

        dock_group = Adw.PreferencesGroup(
            title="Dock & Animações macOS",
            description="Ampliação parabólica ao passar o mouse, efeito Magic Lamp ao minimizar e Lixeira"
        )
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

        mag_row = Adw.ActionRow(title="Ampliação do Dock ao passar o mouse")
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

        self.hover_row = Adw.SwitchRow(title="Animação estilo macOS no Dock (Zoom + Elevação)")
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
                    self._toast("Animação macOS do Dock ativada")
                else:
                    self.mag_scale.set_value(0.0)
                    gset(d2d_schema, "animate-icons", "false")
                    gset(d2d_schema, "animate-icons-unmute", "false")
                    gset(d2d_schema, "open-app-animation", "false")
                    gset(d2d_schema, "animation-magnify", "0.0")
                    gset(d2d_schema, "animation-rise", "0.0")
                    self._toast("Animação macOS do Dock desativada")
            finally:
                self._updating_dock_ui = False

        self.hover_row.connect("notify::active", on_hover_toggled)
        dock_group.add(self.hover_row)

        anim_row = Adw.SwitchRow(
            title="Animação Magic Lamp ao minimizar",
            subtitle="Efeito gênio estilo macOS ao minimizar e restaurar janelas"
        )
        anim_row.set_active(lamp_uuid in enabled_exts)
        anim_row.connect("notify::active", lambda r, _p: self._toggle_extension(
            lamp_uuid, r.get_active(), "Magic Lamp"
        ))
        dock_group.add(anim_row)

        trash_row = Adw.SwitchRow(title="Mostrar Lixeira no Dock")
        trash_row.set_active(cur_trash)
        trash_row.connect("notify::active", lambda r, _p: gset(
            d2d_schema, "trash-icon", "true" if r.get_active() else "false"
        ))
        dock_group.add(trash_row)

        effects_group = Adw.PreferencesGroup(
            title="Efeitos 3D & Janelas",
            description="Efeitos visuais extras para área de trabalho e janelas"
        )
        root.append(effects_group)

        cube_uuid = "desktop-cube@schneegans.github.com"
        cube_row = Adw.SwitchRow(
            title="Cubo 3D ao trocar de Workspace",
            subtitle="Gira as áreas de trabalho em um cubo 3D interativo"
        )
        cube_row.set_active(cube_uuid in enabled_exts)
        cube_row.connect("notify::active", lambda r, _p: self._toggle_extension(
            cube_uuid, r.get_active(), "Cubo 3D"
        ))
        effects_group.add(cube_row)

        wobbly_uuid = "compiz-windows-effect@hermes83.github.com"
        wobbly_row = Adw.SwitchRow(
            title="Janelas Gelatina (estilo Zorin OS)",
            subtitle="Efeito elástico suave ao mover e maximizar janelas"
        )
        wobbly_row.set_active(wobbly_uuid in enabled_exts)
        wobbly_row.connect("notify::active", lambda r, _p: self._toggle_extension(
            wobbly_uuid, r.get_active(), "Janelas Gelatina"
        ))
        effects_group.add(wobbly_row)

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
        icons = "WhiteSur-dark" if mode == "dark" else "WhiteSur-light"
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
