#!/usr/bin/env python3
"""
ZeravoOS Appearance — Configure Desktop Layouts (macOS, Windows 11, Ubuntu),
Themes (Dark/Light), Fonts, Wallpapers, Dock, and Visual Effects.
"""
import os
import shutil
import subprocess
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, Gio, GLib


def gset(schema, key, val):
    subprocess.run(["gsettings", "set", schema, key, str(val)], check=False)


def gget(schema, key):
    res = subprocess.run(
        ["gsettings", "get", schema, key],
        capture_output=True, text=True, check=False
    )
    return res.stdout.strip().strip("'")


class AppearanceWindow(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Appearance")
        self.set_default_size(760, 600)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.set_content(box)

        header = Adw.HeaderBar()
        title_widget = Adw.WindowTitle(
            title="Appearance",
            subtitle="ZeravoOS 24.04 LTS — Layouts, Fontes & Visual"
        )
        header.set_title_widget(title_widget)
        box.append(header)

        scrolled = Gtk.ScrolledWindow()
        scrolled.set_vexpand(True)
        box.append(scrolled)

        clamp = Adw.Clamp(maximum_size=680, margin_top=20, margin_bottom=24, margin_start=16, margin_end=16)
        scrolled.set_child(clamp)

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=20)
        clamp.set_child(content)

        # --- 1. Desktop Layouts ---
        layout_group = Adw.PreferencesGroup(
            title="Layout do Sistema",
            description="Alterne instantaneamente entre estilo macOS, Windows 11 ou Ubuntu Clássico"
        )
        content.append(layout_group)

        layout_row = Adw.ActionRow(title="Estilo de Interface")
        layout_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        layout_box.set_valign(Gtk.Align.CENTER)

        for label, lid in [("macOS", "macos"), ("Windows 11", "windows"), ("Ubuntu", "ubuntu")]:
            btn = Gtk.Button(label=label)
            btn.add_css_class("pill")
            btn.connect("clicked", lambda _b, l=lid: self.apply_layout(l))
            layout_box.append(btn)

        layout_row.add_suffix(layout_box)
        layout_group.add(layout_row)

        # --- 2. Theme & Wallpapers ---
        theme_group = Adw.PreferencesGroup(
            title="Tema & Papel de Parede",
            description="Aparência clara ou escura e plano de fundo"
        )
        content.append(theme_group)

        mode_row = Adw.ActionRow(title="Modo de Cor")
        mode_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        mode_box.set_valign(Gtk.Align.CENTER)
        btn_dark = Gtk.Button(label="Escuro (Dark)")
        btn_dark.add_css_class("pill")
        btn_dark.connect("clicked", lambda _b: self.apply_theme("dark"))
        btn_light = Gtk.Button(label="Claro (Light)")
        btn_light.add_css_class("pill")
        btn_light.connect("clicked", lambda _b: self.apply_theme("light"))
        mode_box.append(btn_dark)
        mode_box.append(btn_light)
        mode_row.add_suffix(mode_box)
        theme_group.add(mode_row)

        wp_row = Adw.ActionRow(title="Wallpapers ZeravoOS & Brasil")
        wp_flow = Gtk.FlowBox()
        wp_flow.set_selection_mode(Gtk.SelectionMode.NONE)
        wp_flow.set_max_children_per_line(3)
        wp_flow.set_row_spacing(6)
        wp_flow.set_column_spacing(6)
        wp_flow.set_valign(Gtk.Align.CENTER)
        for name, path in [
            ("Cupertino (Padrão)", "/usr/share/backgrounds/zeravos/zeravos-cupertino.jpg"),
            ("ZeravoOS Logo", "/usr/share/backgrounds/zeravos/zeravos-brand.jpg"),
            ("Cristo Redentor", "/usr/share/backgrounds/zeravos/zeravos-cristo-redentor.jpg"),
            ("Cataratas do Iguaçu", "/usr/share/backgrounds/zeravos/zeravos-cataratas-iguacu.jpg"),
            ("Lençóis Maranhenses", "/usr/share/backgrounds/zeravos/zeravos-lencois-maranhenses.jpg"),
            ("Montanhas", "/usr/share/backgrounds/zeravos/zeravos-peaks.jpg"),
        ]:
            b = Gtk.Button(label=name)
            b.connect("clicked", lambda _b, p=path: self.apply_wallpaper(p))
            wp_flow.append(b)
        wp_row.add_suffix(wp_flow)
        theme_group.add(wp_row)

        # --- 3. Fonts ---
        font_group = Adw.PreferencesGroup(
            title="Fontes & Escala",
            description="Tipografia da interface, terminal e fator de escala"
        )
        content.append(font_group)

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
        scale_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        scale_box.set_valign(Gtk.Align.CENTER)
        for lbl, val in [("90%", "0.9"), ("100%", "1.0"), ("115%", "1.15"), ("125%", "1.25")]:
            b = Gtk.Button(label=lbl)
            b.connect("clicked", lambda _b, v=val: gset("org.gnome.desktop.interface", "text-scaling-factor", v))
            scale_box.append(b)
        scale_row.add_suffix(scale_box)
        font_group.add(scale_row)

        # --- 4. Dock & Visual Effects ---
        dock_group = Adw.PreferencesGroup(
            title="Dock & Efeitos Visuais",
            description="Tamanho dos ícones, opacidade, animações e comportamento do Dock"
        )
        content.append(dock_group)

        size_row = Adw.ActionRow(title="Tamanho dos Ícones do Dock")
        size_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 32, 64, 4)
        size_scale.set_size_request(200, -1)
        size_scale.set_value(48)
        size_scale.set_draw_value(True)
        size_scale.connect("value-changed", lambda s: gset(
            "org.gnome.shell.extensions.dash-to-dock", "dash-max-icon-size", int(s.get_value())
        ))
        size_row.add_suffix(size_scale)
        dock_group.add(size_row)

        op_row = Adw.ActionRow(title="Opacidade do Dock")
        op_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0.2, 1.0, 0.05)
        op_scale.set_size_request(200, -1)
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

    def apply_layout(self, layout):
        d2d = "org.gnome.shell.extensions.dash-to-dock"
        wm = "org.gnome.desktop.wm.preferences"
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

    def apply_wallpaper(self, path):
        uri = f"file://{path}"
        gset("org.gnome.desktop.background", "picture-uri", uri)
        gset("org.gnome.desktop.background", "picture-uri-dark", uri)
        gset("org.gnome.desktop.screensaver", "picture-uri", uri)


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
