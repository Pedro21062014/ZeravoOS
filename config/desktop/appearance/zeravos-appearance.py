#!/usr/bin/env python3
"""
ZeravoOS Appearance — Professional Desktop Customizer
Switch between macOS, Windows 11, and Ubuntu layouts with visual previews,
browse Brazil & Cupertino wallpapers, configure fonts, themes, and Dock behavior.
"""
import os
import shutil
import subprocess
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, Gio, Gdk, GLib


def gset(schema, key, val):
    subprocess.run(["gsettings", "set", schema, key, str(val)], check=False)


def draw_rounded_rect(cr, x, y, w, h, r):
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -1.5708, 0)
    cr.arc(x + w - r, y + h - r, r, 0, 1.5708)
    cr.arc(x + r, y + h - r, r, 1.5708, 3.1416)
    cr.arc(x + r, y + r, r, 3.1416, 4.7124)
    cr.close_path()


def make_layout_preview(layout_id):
    area = Gtk.DrawingArea()
    area.set_content_width(176)
    area.set_content_height(106)

    def on_draw(drawing_area, cr, w, h):
        # Desktop gradient background
        draw_rounded_rect(cr, 2, 2, w - 4, h - 4, 10)
        cr.clip()
        cr.set_source_rgb(0.11, 0.16, 0.28)
        cr.paint()

        # Subtle accent wave
        cr.set_source_rgba(0.24, 0.56, 0.96, 0.35)
        cr.arc(w * 0.75, h * 0.35, 54, 0, 6.283)
        cr.fill()
        cr.set_source_rgba(0.65, 0.36, 0.88, 0.28)
        cr.arc(w * 0.30, h * 0.65, 48, 0, 6.283)
        cr.fill()

        if layout_id == "macos":
            # Top bar
            cr.set_source_rgba(0.08, 0.08, 0.10, 0.85)
            cr.rectangle(0, 0, w, 12)
            cr.fill()
            # Window
            draw_rounded_rect(cr, 32, 22, 112, 56, 6)
            cr.set_source_rgba(0.16, 0.16, 0.19, 0.96)
            cr.fill()
            # Left traffic lights
            for i, col in enumerate([(1.0, 0.37, 0.34), (1.0, 0.74, 0.18), (0.15, 0.79, 0.25)]):
                cr.set_source_rgb(*col)
                cr.arc(42 + i * 8, 30, 2.5, 0, 6.283)
                cr.fill()
            # Floating bottom dock
            draw_rounded_rect(cr, 36, h - 20, w - 72, 14, 6)
            cr.set_source_rgba(0.10, 0.10, 0.14, 0.88)
            cr.fill()
            for i in range(5):
                draw_rounded_rect(cr, 45 + i * 18, h - 17, 10, 8, 2.5)
                cr.set_source_rgba(0.35 + i * 0.12, 0.65, 0.98, 0.95)
                cr.fill()

        elif layout_id == "windows":
            # Window
            draw_rounded_rect(cr, 28, 16, 120, 64, 6)
            cr.set_source_rgba(0.16, 0.16, 0.19, 0.96)
            cr.fill()
            # Right window buttons
            for i in range(3):
                cr.set_source_rgba(0.85, 0.85, 0.90, 0.8)
                cr.arc(124 + i * 8, 24, 2.2, 0, 6.283)
                cr.fill()
            # Full bottom taskbar
            cr.set_source_rgba(0.09, 0.10, 0.13, 0.92)
            cr.rectangle(0, h - 16, w, 16)
            cr.fill()
            for i in range(5):
                draw_rounded_rect(cr, 48 + i * 16, h - 13, 10, 10, 2)
                cr.set_source_rgba(0.20, 0.65, 1.0, 0.95)
                cr.fill()

        elif layout_id == "ubuntu":
            # Top bar
            cr.set_source_rgba(0.08, 0.08, 0.10, 0.9)
            cr.rectangle(0, 0, w, 12)
            cr.fill()
            # Left full dock
            cr.set_source_rgba(0.10, 0.10, 0.13, 0.88)
            cr.rectangle(0, 12, 18, h - 12)
            cr.fill()
            for i in range(4):
                draw_rounded_rect(cr, 4, 18 + i * 16, 10, 10, 2.5)
                cr.set_source_rgba(0.92, 0.45, 0.25, 0.95)
                cr.fill()
            # Window
            draw_rounded_rect(cr, 34, 22, 118, 62, 6)
            cr.set_source_rgba(0.16, 0.16, 0.19, 0.96)
            cr.fill()
            for i in range(3):
                cr.set_source_rgba(0.85, 0.85, 0.90, 0.8)
                cr.arc(128 + i * 8, 30, 2.2, 0, 6.283)
                cr.fill()

    area.set_draw_func(on_draw)
    return area


CSS = """
.layout-card {
    border-radius: 14px;
    padding: 10px;
    border: 2px solid alpha(@borders, 0.45);
    background-color: alpha(@card_bg_color, 0.75);
    transition: all 150ms ease;
}
.layout-card:hover {
    border-color: alpha(#3584e4, 0.7);
}
.layout-card.active-card {
    border: 2px solid #3584e4;
    background-color: alpha(#3584e4, 0.12);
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
        self.set_default_size(780, 620)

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

        # =========================================================
        # TAB 1: LAYOUTS & TEMA
        # =========================================================
        layouts_page = self._build_layouts_page()
        p1 = stack.add_titled(layouts_page, "layouts", "Layouts & Tema")
        p1.set_icon_name("view-grid-symbolic")

        # =========================================================
        # TAB 2: WALLPAPERS
        # =========================================================
        wp_page = self._build_wallpapers_page()
        p2 = stack.add_titled(wp_page, "wallpapers", "Wallpapers")
        p2.set_icon_name("preferences-desktop-wallpaper-symbolic")

        # =========================================================
        # TAB 3: FONTES & DOCK
        # =========================================================
        fonts_page = self._build_fonts_dock_page()
        p3 = stack.add_titled(fonts_page, "fonts", "Fontes & Dock")
        p3.set_icon_name("preferences-desktop-font-symbolic")

    def _toast(self, msg):
        self.toast_overlay.add_toast(Adw.Toast.new(msg))

    def _build_layouts_page(self):
        scroll = Gtk.ScrolledWindow()
        clamp = Adw.Clamp(maximum_size=700, margin_top=22, margin_bottom=24, margin_start=18, margin_end=18)
        scroll.set_child(clamp)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=22)
        clamp.set_child(root)

        lbl = Gtk.Label(label="Escolha o Layout do Sistema", xalign=0)
        lbl.add_css_class("title-3")
        root.append(lbl)

        self.layout_buttons = {}
        grid = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14, homogeneous=True)
        root.append(grid)

        for title, subtitle, lid in [
            ("macOS Cupertino", "Dock flutuante • Botões à esquerda", "macos"),
            ("Windows 11", "Barra inferior • Botões à direita", "windows"),
            ("Ubuntu Classic", "Dock lateral • Botões à direita", "ubuntu"),
        ]:
            btn = Gtk.Button()
            btn.add_css_class("flat")
            btn.add_css_class("layout-card")
            if lid == "macos":
                btn.add_css_class("active-card")

            vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            vbox.append(make_layout_preview(lid))
            t = Gtk.Label(label=title)
            t.add_css_class("heading")
            s = Gtk.Label(label=subtitle)
            s.add_css_class("caption")
            s.add_css_class("dim-label")
            vbox.append(t)
            vbox.append(s)
            btn.set_child(vbox)
            btn.connect("clicked", lambda _b, l=lid, n=title: self.apply_layout(l, n))
            self.layout_buttons[lid] = btn
            grid.append(btn)

        # Color Mode Group
        mode_group = Adw.PreferencesGroup(
            title="Estilo de Cor (Tema Global)",
            description="Alterna GTK3, Libadwaita GTK4, ícones e painel entre Claro e Escuro"
        )
        root.append(mode_group)

        mode_row = Adw.ActionRow(title="Aparência das Janelas")
        mode_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        mode_box.set_valign(Gtk.Align.CENTER)

        btn_dark = Gtk.Button(label="Modo Escuro (Dark)")
        btn_dark.add_css_class("pill")
        btn_dark.add_css_class("suggested-action")
        btn_dark.connect("clicked", lambda _b: self.apply_theme("dark"))

        btn_light = Gtk.Button(label="Modo Claro (Light)")
        btn_light.add_css_class("pill")
        btn_light.connect("clicked", lambda _b: self.apply_theme("light"))

        mode_box.append(btn_dark)
        mode_box.append(btn_light)
        mode_row.add_suffix(mode_box)
        mode_group.add(mode_row)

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
            title="Dock & Efeitos Visuais",
            description="Tamanho dos ícones, opacidade e animações do sistema"
        )
        root.append(dock_group)

        size_row = Adw.ActionRow(title="Tamanho dos Ícones do Dock")
        size_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 32, 64, 4)
        size_scale.set_size_request(210, -1)
        size_scale.set_value(48)
        size_scale.set_draw_value(True)
        size_scale.connect("value-changed", lambda s: gset(
            "org.gnome.shell.extensions.dash-to-dock", "dash-max-icon-size", int(s.get_value())
        ))
        size_row.add_suffix(size_scale)
        dock_group.add(size_row)

        op_row = Adw.ActionRow(title="Opacidade do Dock")
        op_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0.2, 1.0, 0.05)
        op_scale.set_size_request(210, -1)
        op_scale.set_value(0.68)
        op_scale.set_draw_value(True)
        op_scale.connect("value-changed", lambda s: gset(
            "org.gnome.shell.extensions.dash-to-dock", "background-opacity", round(s.get_value(), 2)
        ))
        op_row.add_suffix(op_scale)
        dock_group.add(op_row)

        anim_row = Adw.SwitchRow(title="Animações & Efeitos de Janela")
        anim_row.set_active(True)
        anim_row.connect("notify::active", lambda r, _p: gset(
            "org.gnome.desktop.interface", "enable-animations", "true" if r.get_active() else "false"
        ))
        dock_group.add(anim_row)

        trash_row = Adw.SwitchRow(title="Mostrar Lixeira no Dock")
        trash_row.set_active(True)
        trash_row.connect("notify::active", lambda r, _p: gset(
            "org.gnome.shell.extensions.dash-to-dock", "show-trash", "true" if r.get_active() else "false"
        ))
        dock_group.add(trash_row)

        return scroll

    def apply_layout(self, layout, label):
        d2d = "org.gnome.shell.extensions.dash-to-dock"
        wm = "org.gnome.desktop.wm.preferences"
        for lid, btn in self.layout_buttons.items():
            if lid == layout:
                btn.add_css_class("active-card")
            else:
                btn.remove_css_class("active-card")

        if layout == "macos":
            gset(d2d, "dock-position", "BOTTOM")
            gset(d2d, "extend-height", "false")
            gset(d2d, "force-straight-corner", "false")
            gset(d2d, "show-apps-at-top", "false")
            gset(d2d, "always-center-icons", "true")
            gset(d2d, "background-opacity", "0.68")
            gset(wm, "button-layout", "close,minimize,maximize:")
        elif layout == "windows":
            gset(d2d, "dock-position", "BOTTOM")
            gset(d2d, "extend-height", "true")
            gset(d2d, "force-straight-corner", "true")
            gset(d2d, "show-apps-at-top", "true")
            gset(d2d, "always-center-icons", "true")
            gset(d2d, "background-opacity", "0.88")
            gset(wm, "button-layout", ":minimize,maximize,close")
        elif layout == "ubuntu":
            gset(d2d, "dock-position", "LEFT")
            gset(d2d, "extend-height", "true")
            gset(d2d, "force-straight-corner", "true")
            gset(d2d, "show-apps-at-top", "false")
            gset(d2d, "always-center-icons", "false")
            gset(d2d, "background-opacity", "0.78")
            gset(wm, "button-layout", ":minimize,maximize,close")
        self._toast(f"Layout aplicado: {label}")

    def apply_theme(self, mode):
        theme = "WhiteSur-Dark" if mode == "dark" else "WhiteSur-Light"
        icons = "WhiteSur-dark" if mode == "dark" else "WhiteSur-light"
        scheme = "prefer-dark" if mode == "dark" else "default"
        gset("org.gnome.desktop.interface", "color-scheme", scheme)
        gset("org.gnome.desktop.interface", "gtk-theme", theme)
        gset("org.gnome.desktop.interface", "icon-theme", icons)
        gset("org.gnome.shell.extensions.user-theme", "name", theme)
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
            win = AppearanceWindow(self)
        win.present()


if __name__ == "__main__":
    app = AppearanceApp()
    app.run(None)
