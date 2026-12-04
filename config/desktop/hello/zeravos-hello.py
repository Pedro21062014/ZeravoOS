#!/usr/bin/env python3
"""
ZeravoOS Hello — Segurança, Biometria (fprintd), Chaves FIDO2 (pam-u2f) e Passkeys no Navegador.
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
    if os.geteuid() == 0:
        return cmd_list
    test = subprocess.run(["sudo", "-n", "true"], capture_output=True)
    if test.returncode == 0:
        return ["sudo", "-n"] + cmd_list
    if shutil.which("pkexec"):
        return ["pkexec"] + cmd_list
    return ["sudo"] + cmd_list


class HelloWindow(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="ZeravoOS Hello")
        self.set_icon_name("zeravos-hello")
        self.set_default_size(680, 560)

        self.toast_overlay = Adw.ToastOverlay()
        self.set_content(self.toast_overlay)

        toolbar = Adw.ToolbarView()
        self.toast_overlay.set_child(toolbar)

        header = Adw.HeaderBar()
        btn_refresh = Gtk.Button(icon_name="view-refresh-symbolic", tooltip_text="Atualizar status")
        btn_refresh.connect("clicked", lambda _b: self.refresh_status())
        header.pack_start(btn_refresh)
        toolbar.add_top_bar(header)

        scroll = Gtk.ScrolledWindow()
        clamp = Adw.Clamp(maximum_size=640, margin_top=22, margin_bottom=24, margin_start=18, margin_end=18)
        scroll.set_child(clamp)
        toolbar.set_content(scroll)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        clamp.set_child(root)

        # Hero banner
        hero_grp = Adw.PreferencesGroup()
        hero_row = Adw.ActionRow(
            title="ZeravoOS Hello — Autenticação Segura",
            subtitle="Biometria, Chaves FIDO2 e Passkeys integrados ao Chaveiro do Sistema e ao Navegador"
        )
        ico = Gtk.Image.new_from_icon_name("zeravos-hello")
        ico.set_pixel_size(44)
        hero_row.add_prefix(ico)
        hero_grp.add(hero_row)
        root.append(hero_grp)

        # 1. Fingerprint / Biometrics
        fp_grp = Adw.PreferencesGroup(
            title="Impressão Digital (Biometria)",
            description="Desbloqueie o ZeravoOS, autorize sudo e confirmações do sistema com o leitor biométrico"
        )
        self.fp_row = Adw.ActionRow(title="Leitor Biométrico", subtitle="Verificando hardware...")
        fp_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, valign=Gtk.Align.CENTER)
        self.btn_fp_enroll = Gtk.Button(label="Cadastrar Digital")
        self.btn_fp_enroll.add_css_class("pill")
        self.btn_fp_enroll.add_css_class("suggested-action")
        self.btn_fp_enroll.connect("clicked", lambda _b: self.enroll_fingerprint())
        self.btn_fp_clear = Gtk.Button(label="Remover")
        self.btn_fp_clear.add_css_class("pill")
        self.btn_fp_clear.connect("clicked", lambda _b: self.clear_fingerprints())
        fp_box.append(self.btn_fp_enroll)
        fp_box.append(self.btn_fp_clear)
        self.fp_row.add_suffix(fp_box)
        fp_grp.add(self.fp_row)
        root.append(fp_grp)

        # 2. Passkeys & FIDO2 Security Keys
        pk_grp = Adw.PreferencesGroup(
            title="Passkeys & Chaves de Segurança (FIDO2 / WebAuthn)",
            description="Autenticação sem senha em sites (Google, GitHub, Microsoft) e no login do sistema"
        )
        self.u2f_row = Adw.ActionRow(
            title="Chave de Segurança USB (FIDO2 / YubiKey)",
            subtitle="Verificando registro local..."
        )
        btn_u2f = Gtk.Button(label="Registrar Chave FIDO2")
        btn_u2f.add_css_class("pill")
        btn_u2f.set_valign(Gtk.Align.CENTER)
        btn_u2f.connect("clicked", lambda _b: self.register_u2f_key())
        self.u2f_row.add_suffix(btn_u2f)
        pk_grp.add(self.u2f_row)

        brave_row = Adw.ActionRow(
            title="Passkeys no Navegador Brave",
            subtitle="Gerencie suas Chaves de Acesso (Passkeys) sincronizadas e protegidas pelo Chaveiro do Sistema"
        )
        btn_brave = Gtk.Button(label="Abrir Passkeys")
        btn_brave.add_css_class("pill")
        btn_brave.add_css_class("suggested-action")
        btn_brave.set_valign(Gtk.Align.CENTER)
        btn_brave.connect("clicked", lambda _b: subprocess.Popen(["brave-browser", "brave://password-manager/settings"]))
        brave_row.add_suffix(btn_brave)
        pk_grp.add(brave_row)
        root.append(pk_grp)

        # 3. System Keyring & Account Security
        kr_grp = Adw.PreferencesGroup(
            title="Chaveiro do Sistema & Senha da Conta",
            description="O GNOME Keyring protege automaticamente senhas de Wi-Fi, navegador e certificados"
        )
        self.kr_row = Adw.ActionRow(title="GNOME Keyring", subtitle="Verificando...")
        btn_users = Gtk.Button(label="Configurações de Conta")
        btn_users.add_css_class("pill")
        btn_users.set_valign(Gtk.Align.CENTER)
        btn_users.connect("clicked", lambda _b: subprocess.Popen(["gnome-control-center", "system"]))
        self.kr_row.add_suffix(btn_users)
        kr_grp.add(self.kr_row)
        root.append(kr_grp)

        # Status log expander
        self.log_exp = Gtk.Expander(label="Registro de autenticação")
        self.log_buf = Gtk.TextBuffer()
        tv = Gtk.TextView(buffer=self.log_buf, editable=False, monospace=True)
        tv.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        lscroll = Gtk.ScrolledWindow(min_content_height=110)
        lscroll.set_child(tv)
        self.log_exp.set_child(lscroll)
        self.log_exp.set_visible(False)
        root.append(self.log_exp)

        GLib.idle_add(self.refresh_status)

    def _toast(self, msg):
        self.toast_overlay.add_toast(Adw.Toast.new(msg))

    def _log(self, txt):
        GLib.idle_add(lambda: (
            self.log_exp.set_visible(True),
            self.log_buf.insert(self.log_buf.get_end_iter(), txt)
        ))

    def refresh_status(self):
        # Check fingerprint reader
        if shutil.which("fprintd-list"):
            res = subprocess.run(["fprintd-list", os.environ.get("USER", "zeravo")], capture_output=True, text=True, check=False)
            out = (res.stdout + res.stderr).strip()
            if "No devices available" in out or res.returncode != 0:
                self.fp_row.set_subtitle("Nenhum leitor de impressão digital detectado neste aparelho")
                self.btn_fp_enroll.set_sensitive(False)
                self.btn_fp_clear.set_sensitive(False)
            elif "Fingerprints for user" in out and " - " in out:
                self.fp_row.set_subtitle("Biometria ativa — digital cadastrada para login e sudo")
                self.btn_fp_enroll.set_sensitive(True)
                self.btn_fp_clear.set_sensitive(True)
            else:
                self.fp_row.set_subtitle("Leitor detectado! Clique em 'Cadastrar Digital' para ativar")
                self.btn_fp_enroll.set_sensitive(True)
                self.btn_fp_clear.set_sensitive(False)
        else:
            self.fp_row.set_subtitle("Serviço fprintd não instalado")
            self.btn_fp_enroll.set_sensitive(False)
            self.btn_fp_clear.set_sensitive(False)

        # Check FIDO2 / U2F keys
        u2f_path = os.path.expanduser("~/.config/Yubico/u2f_keys")
        if os.path.exists(u2f_path) and os.path.getsize(u2f_path) > 0:
            self.u2f_row.set_subtitle("Chave FIDO2 cadastrada em ~/.config/Yubico/u2f_keys")
        else:
            self.u2f_row.set_subtitle("Conecte uma chave USB FIDO2/Passkey para registrar no sistema")

        # Check gnome-keyring
        kr = subprocess.run(["pgrep", "-x", "gnome-keyring-d"], capture_output=True, check=False)
        if kr.returncode == 0:
            self.kr_row.set_subtitle("Ativo e protegendo senhas do Wi-Fi e do navegador")
        else:
            self.kr_row.set_subtitle("Disponível (inicia automaticamente no login)")

    def enroll_fingerprint(self):
        self._toast("Toque várias vezes no leitor biométrico...")
        self.log_buf.set_text("")
        self.log_exp.set_visible(True)
        self.log_exp.set_expanded(True)

        def worker():
            proc = subprocess.Popen(["fprintd-enroll"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            for line in proc.stdout:
                self._log(line)
            ok = proc.wait() == 0
            if ok:
                subprocess.run(run_privileged(["pam-auth-update", "--enable", "fprintd"]), check=False)
            GLib.idle_add(lambda: (
                self._toast("Digital cadastrada com sucesso!" if ok else "Falha ao cadastrar digital"),
                self.refresh_status()
            ))

        threading.Thread(target=worker, daemon=True).start()

    def clear_fingerprints(self):
        subprocess.run(["fprintd-delete", os.environ.get("USER", "zeravo")], check=False)
        self._toast("Digitais removidas")
        self.refresh_status()

    def register_u2f_key(self):
        if not shutil.which("pamu2fcfg"):
            self._toast("Ferramenta pamu2fcfg não instalada")
            return
        self._toast("Toque na sua chave de segurança USB FIDO2 agora...")
        self.log_buf.set_text("Aguardando toque na chave FIDO2...\n")
        self.log_exp.set_visible(True)
        self.log_exp.set_expanded(True)

        def worker():
            res = subprocess.run(["pamu2fcfg"], capture_output=True, text=True, check=False)
            if res.returncode == 0 and res.stdout.strip():
                cfg_dir = os.path.expanduser("~/.config/Yubico")
                os.makedirs(cfg_dir, exist_ok=True)
                with open(os.path.join(cfg_dir, "u2f_keys"), "w", encoding="utf-8") as f:
                    f.write(res.stdout)
                self._log("Chave FIDO2 registrada com sucesso!\n")
                GLib.idle_add(lambda: (self._toast("Chave FIDO2 registrada!"), self.refresh_status()))
            else:
                self._log(res.stderr or "Nenhuma chave FIDO2 detectada.\n")
                GLib.idle_add(lambda: self._toast("Nenhuma chave FIDO2 detectada"))

        threading.Thread(target=worker, daemon=True).start()


class HelloApp(Adw.Application):
    def __init__(self):
        super().__init__(application_id="org.zeravos.Hello")

    def do_activate(self):
        win = self.props.active_window
        if not win:
            win = HelloWindow(self)
        win.present()


if __name__ == "__main__":
    HelloApp().run(None)
