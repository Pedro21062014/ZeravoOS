#!/usr/bin/env python3
"""
ZeravoOS Security — Central de Segurança estilo Windows Defender com
Antivírus (ClamAV / ClamTK + atualização automática configurável) e Firewall (UFW).
"""
import datetime
import os
import re
import shutil
import subprocess
import sys
import threading
import gi

sys.path.insert(0, "/usr/local/lib/zeravos")
from i18n import T

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, Gdk, Gio, GLib

HELPER_BIN = "/usr/local/bin/zeravos-security-helper"
UFW_CACHE = "/var/lib/zeravos/ufw-status.txt"
AV_SCHED_FILE = "/var/lib/zeravos/av-schedule"
QUARANTINE_DIR = os.path.expanduser("~/.clamtk/viruses")
CLAMAV_DB_FILES = (
    "/var/lib/clamav/daily.cld",
    "/var/lib/clamav/daily.cvd",
    "/var/lib/clamav/main.cld",
    "/var/lib/clamav/main.cvd",
)

SCHED_KEYS = ("off", "6h", "daily", "weekly")
IN_POL_KEYS = ("deny", "reject", "allow")
OUT_POL_KEYS = ("allow", "deny")

CSS = b"""
.sec-hero-ok {
    background: linear-gradient(135deg, alpha(#10b981, 0.18), alpha(#0ea5e9, 0.14));
    border: 1px solid alpha(#10b981, 0.35);
    border-radius: 14px;
    padding: 16px 18px;
}
.sec-hero-warn {
    background: linear-gradient(135deg, alpha(#f59e0b, 0.18), alpha(#ef4444, 0.12));
    border: 1px solid alpha(#f59e0b, 0.40);
    border-radius: 14px;
    padding: 16px 18px;
}
.sec-badge-ok {
    background: alpha(#10b981, 0.18);
    color: #10b981;
    border-radius: 999px;
    padding: 3px 10px;
    font-weight: 700;
    font-size: 12px;
}
.sec-badge-warn {
    background: alpha(#f59e0b, 0.20);
    color: #d97706;
    border-radius: 999px;
    padding: 3px 10px;
    font-weight: 700;
    font-size: 12px;
}
.sec-shield-ok {
    color: #10b981;
}
.sec-shield-warn {
    color: #f59e0b;
}
"""


def run_privileged(cmd_list):
    if os.geteuid() == 0:
        return cmd_list
    test = subprocess.run(["sudo", "-n", "true"], capture_output=True)
    if test.returncode == 0:
        return ["sudo", "-n"] + cmd_list
    if shutil.which("pkexec"):
        return ["pkexec"] + cmd_list
    return ["sudo"] + cmd_list


def read_av_db_info():
    """Return (has_db, last_updated_str, days_old)."""
    newest = None
    for path in CLAMAV_DB_FILES:
        if os.path.exists(path):
            mtime = os.path.getmtime(path)
            if newest is None or mtime > newest:
                newest = mtime
    if newest is None:
        return (False, "Base de vírus não baixada ainda", 999)
    dt = datetime.datetime.fromtimestamp(newest)
    days = (datetime.datetime.now() - dt).days
    return (True, dt.strftime("%d/%m/%Y %H:%M"), days)


def read_av_schedule():
    """Return one of 'off', '6h', 'daily', 'weekly'."""
    if os.path.exists(AV_SCHED_FILE):
        try:
            val = open(AV_SCHED_FILE, encoding="utf-8").read().strip()
            if val in SCHED_KEYS:
                return val
        except OSError:
            pass
    # Fallback: inspect systemd units & freshclam.conf
    wk = subprocess.run(
        ["systemctl", "is-enabled", "zeravos-freshclam-weekly.timer"],
        capture_output=True, text=True, check=False,
    )
    if wk.returncode == 0:
        return "weekly"
    fc = subprocess.run(
        ["systemctl", "is-enabled", "clamav-freshclam"],
        capture_output=True, text=True, check=False,
    )
    if fc.returncode != 0:
        return "off"
    try:
        with open("/etc/clamav/freshclam.conf", encoding="utf-8") as f:
            for line in f:
                m = re.match(r"^\s*Checks\s+(\d+)", line)
                if m:
                    n = int(m.group(1))
                    return "6h" if n >= 4 else "daily"
    except OSError:
        pass
    return "daily"


def read_ufw_state():
    """Read UFW status, default policies, and rules without requiring root."""
    enabled = False
    in_pol = "deny"
    out_pol = "allow"
    rules = []

    # 1. Config files (world-readable)
    try:
        with open("/etc/ufw/ufw.conf", encoding="utf-8") as f:
            for line in f:
                if line.strip().startswith("ENABLED="):
                    enabled = line.strip().split("=", 1)[1].strip().lower() == "yes"
    except OSError:
        pass

    try:
        with open("/etc/default/ufw", encoding="utf-8") as f:
            for line in f:
                s = line.strip()
                if s.startswith("DEFAULT_INPUT_POLICY="):
                    v = s.split("=", 1)[1].strip().strip('"').lower()
                    in_pol = "deny" if v == "drop" else ("allow" if v == "accept" else "reject")
                elif s.startswith("DEFAULT_OUTPUT_POLICY="):
                    v = s.split("=", 1)[1].strip().strip('"').lower()
                    out_pol = "allow" if v == "accept" else "deny"
    except OSError:
        pass

    # 2. Cached output from helper (or direct ufw if root)
    raw = ""
    if os.geteuid() == 0 and shutil.which("ufw"):
        v = subprocess.run(["ufw", "status", "verbose"], capture_output=True, text=True, check=False)
        n = subprocess.run(["ufw", "status", "numbered"], capture_output=True, text=True, check=False)
        raw = "===VERBOSE===\n" + (v.stdout or "") + "\n===NUMBERED===\n" + (n.stdout or "")
    elif os.path.exists(UFW_CACHE):
        try:
            raw = open(UFW_CACHE, encoding="utf-8").read()
        except OSError:
            pass

    if raw:
        if "Status: active" in raw:
            enabled = True
        elif "Status: inactive" in raw:
            enabled = False
        m_def = re.search(r"Default:\s+(\w+)\s+\(incoming\),\s+(\w+)\s+\(outgoing\)", raw)
        if m_def:
            in_pol = m_def.group(1).lower()
            out_pol = m_def.group(2).lower()
        in_num = False
        for line in raw.splitlines():
            if line.strip() == "===NUMBERED===":
                in_num = True
                continue
            if not in_num:
                continue
            m_rule = re.match(r"^\[\s*(\d+)\]\s+(.+?)\s{2,}(ALLOW|DENY|REJECT|LIMIT)(\s+IN|\s+OUT)?\s{2,}(.+)$", line)
            if m_rule:
                rules.append({
                    "num": m_rule.group(1),
                    "to": m_rule.group(2).strip(),
                    "action": (m_rule.group(3) + (m_rule.group(4) or "")).strip(),
                    "from": m_rule.group(5).strip(),
                })

    return {
        "enabled": enabled,
        "incoming": in_pol if in_pol in IN_POL_KEYS else "deny",
        "outgoing": out_pol if out_pol in OUT_POL_KEYS else "allow",
        "rules": rules,
    }


def list_quarantine():
    if not os.path.isdir(QUARANTINE_DIR):
        return []
    try:
        return sorted(
            f for f in os.listdir(QUARANTINE_DIR)
            if os.path.isfile(os.path.join(QUARANTINE_DIR, f))
        )
    except OSError:
        return []


class SecurityWindow(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title=T("sec_title"))
        self.set_icon_name("zeravos-security")
        self.set_default_size(780, 620)

        self._updating_ui = False
        self._scan_proc = None
        self._pulse_id = None
        self._rule_rows = []

        prov = Gtk.CssProvider()
        prov.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        self.toast_overlay = Adw.ToastOverlay()
        self.set_content(self.toast_overlay)

        toolbar = Adw.ToolbarView()
        self.toast_overlay.set_child(toolbar)

        self.stack = Adw.ViewStack()
        self.stack.set_vexpand(True)

        header = Adw.HeaderBar()
        switcher = Adw.ViewSwitcher()
        switcher.set_stack(self.stack)
        switcher.set_policy(Adw.ViewSwitcherPolicy.WIDE)
        header.set_title_widget(switcher)

        btn_refresh = Gtk.Button(icon_name="view-refresh-symbolic", tooltip_text=T("refresh"))
        btn_refresh.connect("clicked", lambda _b: self.refresh_all())
        header.pack_start(btn_refresh)
        toolbar.add_top_bar(header)

        # Build the 3 pages
        self._build_overview_page()
        self._build_antivirus_page()
        self._build_firewall_page()

        toolbar.set_content(self.stack)
        self.refresh_all()

    # ------------------------------------------------------------------
    # Page 1: Overview (Windows Defender Dashboard)
    # ------------------------------------------------------------------
    def _build_overview_page(self):
        scroll = Gtk.ScrolledWindow()
        clamp = Adw.Clamp(maximum_size=700, margin_top=22, margin_bottom=24, margin_start=18, margin_end=18)
        scroll.set_child(clamp)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=20)
        clamp.set_child(root)

        # Hero status banner
        self.hero_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
        self.hero_box.add_css_class("sec-hero-ok")
        self.hero_icon = Gtk.Image.new_from_icon_name("security-high-symbolic")
        self.hero_icon.set_pixel_size(48)
        self.hero_icon.add_css_class("sec-shield-ok")
        self.hero_box.append(self.hero_icon)

        hero_text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, valign=Gtk.Align.CENTER)
        self.hero_title = Gtk.Label(label=T("sec_status_protected"), xalign=0)
        self.hero_title.add_css_class("title-2")
        self.hero_sub = Gtk.Label(label=T("sec_status_sub_ok"), xalign=0, wrap=True)
        self.hero_sub.add_css_class("dim-label")
        hero_text.append(self.hero_title)
        hero_text.append(self.hero_sub)
        self.hero_box.append(hero_text)
        root.append(self.hero_box)

        # Security areas cards
        grp = Adw.PreferencesGroup(title=T("sec_areas_grp"))

        # 1. Antivirus card
        self.ov_av_row = Adw.ActionRow(title=T("sec_av_card"), subtitle="...")
        av_ico = Gtk.Image.new_from_icon_name("security-high-symbolic")
        av_ico.set_pixel_size(28)
        self.ov_av_row.add_prefix(av_ico)
        self.ov_av_badge = Gtk.Label(label="OK", valign=Gtk.Align.CENTER)
        self.ov_av_badge.add_css_class("sec-badge-ok")
        btn_av = Gtk.Button(label=T("sec_manage"), valign=Gtk.Align.CENTER)
        btn_av.add_css_class("pill")
        btn_av.connect("clicked", lambda _b: self.stack.set_visible_child_name("antivirus"))
        av_suf = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10, valign=Gtk.Align.CENTER)
        av_suf.append(self.ov_av_badge)
        av_suf.append(btn_av)
        self.ov_av_row.add_suffix(av_suf)
        grp.add(self.ov_av_row)

        # 2. Firewall card
        self.ov_fw_row = Adw.ActionRow(title=T("sec_fw_card"), subtitle="...")
        fw_ico = Gtk.Image.new_from_icon_name("network-wired-symbolic")
        fw_ico.set_pixel_size(28)
        self.ov_fw_row.add_prefix(fw_ico)
        self.ov_fw_badge = Gtk.Label(label="OK", valign=Gtk.Align.CENTER)
        self.ov_fw_badge.add_css_class("sec-badge-ok")
        btn_fw = Gtk.Button(label=T("sec_manage"), valign=Gtk.Align.CENTER)
        btn_fw.add_css_class("pill")
        btn_fw.connect("clicked", lambda _b: self.stack.set_visible_child_name("firewall"))
        fw_suf = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10, valign=Gtk.Align.CENTER)
        fw_suf.append(self.ov_fw_badge)
        fw_suf.append(btn_fw)
        self.ov_fw_row.add_suffix(fw_suf)
        grp.add(self.ov_fw_row)

        # 3. ZeravoOS Hello card
        hello_row = Adw.ActionRow(title=T("sec_hello_card"), subtitle=T("sec_hello_sub"))
        h_ico = Gtk.Image.new_from_icon_name("zeravos-hello")
        h_ico.set_pixel_size(28)
        hello_row.add_prefix(h_ico)
        btn_hello = Gtk.Button(label=T("open"), valign=Gtk.Align.CENTER)
        btn_hello.add_css_class("pill")
        btn_hello.connect("clicked", lambda _b: self._launch_cmd(["zeravos-hello"]))
        hello_row.add_suffix(btn_hello)
        grp.add(hello_row)

        root.append(grp)

        # Quick actions on Dashboard
        quick_grp = Adw.PreferencesGroup(title="Ações Rápidas")
        qa_row = Adw.ActionRow(
            title=T("sec_scan_quick"),
            subtitle=T("sec_scan_quick_sub"),
        )
        btn_qa_scan = Gtk.Button(label=T("sec_scan_btn"), valign=Gtk.Align.CENTER)
        btn_qa_scan.add_css_class("pill")
        btn_qa_scan.add_css_class("suggested-action")
        btn_qa_scan.connect("clicked", lambda _b: (self.stack.set_visible_child_name("antivirus"), self.start_quick_scan()))
        qa_row.add_suffix(btn_qa_scan)
        quick_grp.add(qa_row)

        upd_row = Adw.ActionRow(
            title=T("sec_av_db_title"),
            subtitle="Baixar assinaturas de vírus mais recentes via Freshclam",
        )
        btn_qa_upd = Gtk.Button(label=T("sec_av_update_now"), valign=Gtk.Align.CENTER)
        btn_qa_upd.add_css_class("pill")
        btn_qa_upd.connect("clicked", lambda _b: (self.stack.set_visible_child_name("antivirus"), self.update_virus_db()))
        upd_row.add_suffix(btn_qa_upd)
        quick_grp.add(upd_row)
        root.append(quick_grp)

        page = self.stack.add_titled(scroll, "overview", T("sec_tab_overview"))
        page.set_icon_name("security-high-symbolic")

    # ------------------------------------------------------------------
    # Page 2: Antivirus (ClamAV + ClamTK + Auto-Update Schedule)
    # ------------------------------------------------------------------
    def _build_antivirus_page(self):
        scroll = Gtk.ScrolledWindow()
        clamp = Adw.Clamp(maximum_size=700, margin_top=22, margin_bottom=24, margin_start=18, margin_end=18)
        scroll.set_child(clamp)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        clamp.set_child(root)

        # 1. Virus Definitions & Automatic Update Schedule
        defs_grp = Adw.PreferencesGroup(title=T("sec_av_defs_grp"))

        self.av_db_row = Adw.ActionRow(title=T("sec_av_db_title"), subtitle="...")
        self.btn_av_update = Gtk.Button(label=T("sec_av_update_now"), valign=Gtk.Align.CENTER)
        self.btn_av_update.add_css_class("pill")
        self.btn_av_update.add_css_class("suggested-action")
        self.btn_av_update.connect("clicked", lambda _b: self.update_virus_db())
        self.av_db_row.add_suffix(self.btn_av_update)
        defs_grp.add(self.av_db_row)

        sched_labels = [
            T("sec_sched_off"),
            T("sec_sched_6h"),
            T("sec_sched_daily"),
            T("sec_sched_weekly"),
        ]
        self.av_sched_row = Adw.ComboRow(
            title=T("sec_av_auto_title"),
            subtitle=T("sec_av_auto_sub"),
        )
        self.av_sched_row.set_model(Gtk.StringList.new(sched_labels))
        self.av_sched_row.connect("notify::selected", self._on_av_schedule_changed)
        defs_grp.add(self.av_sched_row)
        root.append(defs_grp)

        # 2. Threat Scanning
        scan_grp = Adw.PreferencesGroup(title=T("sec_av_scan_grp"))

        q_row = Adw.ActionRow(title=T("sec_scan_quick"), subtitle=T("sec_scan_quick_sub"))
        self.btn_quick = Gtk.Button(label=T("sec_scan_btn"), valign=Gtk.Align.CENTER)
        self.btn_quick.add_css_class("pill")
        self.btn_quick.add_css_class("suggested-action")
        self.btn_quick.connect("clicked", lambda _b: self.start_quick_scan())
        q_row.add_suffix(self.btn_quick)
        scan_grp.add(q_row)

        f_row = Adw.ActionRow(title=T("sec_scan_full"), subtitle=T("sec_scan_full_sub"))
        self.btn_full = Gtk.Button(label=T("sec_scan_btn"), valign=Gtk.Align.CENTER)
        self.btn_full.add_css_class("pill")
        self.btn_full.connect("clicked", lambda _b: self.start_full_scan())
        f_row.add_suffix(self.btn_full)
        scan_grp.add(f_row)

        c_row = Adw.ActionRow(title=T("sec_scan_custom"), subtitle=T("sec_scan_custom_sub"))
        self.btn_custom = Gtk.Button(label=T("open"), valign=Gtk.Align.CENTER)
        self.btn_custom.add_css_class("pill")
        self.btn_custom.connect("clicked", lambda _b: self.pick_custom_folder())
        c_row.add_suffix(self.btn_custom)
        scan_grp.add(c_row)

        self.auto_quar_switch = Adw.SwitchRow(
            title=T("sec_auto_quar"),
            subtitle="~/.clamtk/viruses",
        )
        self.auto_quar_switch.set_active(True)
        scan_grp.add(self.auto_quar_switch)
        root.append(scan_grp)

        # Live Scan Progress Box (hidden until active)
        self.scan_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.scan_box.set_visible(False)
        top_scan = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.scan_status_lbl = Gtk.Label(label="", xalign=0, hexpand=True)
        self.scan_status_lbl.add_css_class("heading")
        self.btn_stop_scan = Gtk.Button(label=T("sec_scan_stop"))
        self.btn_stop_scan.add_css_class("destructive-action")
        self.btn_stop_scan.add_css_class("pill")
        self.btn_stop_scan.connect("clicked", lambda _b: self.stop_scan())
        top_scan.append(self.scan_status_lbl)
        top_scan.append(self.btn_stop_scan)
        self.scan_bar = Gtk.ProgressBar()
        self.scan_box.append(top_scan)
        self.scan_box.append(self.scan_bar)
        root.append(self.scan_box)

        # 3. Quarantine & ClamTK
        tk_grp = Adw.PreferencesGroup(title=T("sec_clamtk_grp"))

        self.quar_row = Adw.ActionRow(title=T("sec_quar_title"), subtitle="...")
        self.btn_quar_clear = Gtk.Button(label=T("sec_quar_clear"), valign=Gtk.Align.CENTER)
        self.btn_quar_clear.add_css_class("pill")
        self.btn_quar_clear.connect("clicked", lambda _b: self.clear_quarantine())
        self.quar_row.add_suffix(self.btn_quar_clear)
        tk_grp.add(self.quar_row)

        clamtk_row = Adw.ActionRow(title="ClamTK", subtitle=T("sec_clamtk_sub"))
        btn_clamtk = Gtk.Button(label=T("sec_open_clamtk"), valign=Gtk.Align.CENTER)
        btn_clamtk.add_css_class("pill")
        btn_clamtk.connect("clicked", lambda _b: self._launch_cmd(["clamtk"]))
        clamtk_row.add_suffix(btn_clamtk)
        tk_grp.add(clamtk_row)
        root.append(tk_grp)

        # Log expander
        self.log_exp = Gtk.Expander(label=T("sec_log_label"))
        self.log_buf = Gtk.TextBuffer()
        tv = Gtk.TextView(buffer=self.log_buf, editable=False, monospace=True, wrap_mode=Gtk.WrapMode.WORD_CHAR)
        tv.set_top_margin(8)
        tv.set_bottom_margin(8)
        tv.set_left_margin(10)
        tv.set_right_margin(10)
        log_sw = Gtk.ScrolledWindow(min_content_height=160)
        log_sw.set_child(tv)
        self.log_exp.set_child(log_sw)
        root.append(self.log_exp)

        page = self.stack.add_titled(scroll, "antivirus", T("sec_tab_av"))
        page.set_icon_name("system-search-symbolic")

    # ------------------------------------------------------------------
    # Page 3: Firewall (UFW)
    # ------------------------------------------------------------------
    def _build_firewall_page(self):
        scroll = Gtk.ScrolledWindow()
        clamp = Adw.Clamp(maximum_size=700, margin_top=22, margin_bottom=24, margin_start=18, margin_end=18)
        scroll.set_child(clamp)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        clamp.set_child(root)

        # 1. Master Switch & Policies
        fw_grp = Adw.PreferencesGroup(title=T("sec_fw_main_grp"))

        self.fw_switch = Adw.SwitchRow(
            title=T("sec_fw_toggle"),
            subtitle=T("sec_fw_toggle_sub"),
        )
        self.fw_switch.connect("notify::active", self._on_fw_toggled)
        fw_grp.add(self.fw_switch)

        self.fw_in_combo = Adw.ComboRow(title=T("sec_fw_in_pol"))
        self.fw_in_combo.set_model(Gtk.StringList.new([
            T("sec_pol_deny"),
            T("sec_pol_reject"),
            T("sec_pol_allow"),
        ]))
        self.fw_in_combo.connect("notify::selected", self._on_fw_in_changed)
        fw_grp.add(self.fw_in_combo)

        self.fw_out_combo = Adw.ComboRow(title=T("sec_fw_out_pol"))
        self.fw_out_combo.set_model(Gtk.StringList.new([
            T("sec_pol_allow"),
            T("sec_pol_deny"),
        ]))
        self.fw_out_combo.connect("notify::selected", self._on_fw_out_changed)
        fw_grp.add(self.fw_out_combo)
        root.append(fw_grp)

        # 2. Quick Service Presets
        presets_grp = Adw.PreferencesGroup(title=T("sec_fw_presets"))
        presets = [
            ("SSH (22/tcp)", "Acesso remoto seguro via terminal", "22/tcp"),
            ("HTTP / HTTPS (80, 443/tcp)", "Servidor web local ou desenvolvimento", "80/tcp"),
            ("Compartilhamento Local (Samba)", "Pastas compartilhadas na rede local", "Samba"),
            ("KDE Connect (1714:1764)", "Integração com celular Android/iOS na rede local", "1714:1764/tcp"),
        ]
        for title, sub, spec in presets:
            row = Adw.ActionRow(title=title, subtitle=sub)
            bx = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6, valign=Gtk.Align.CENTER)
            b_allow = Gtk.Button(label=T("sec_pol_allow"))
            b_allow.add_css_class("pill")
            b_allow.connect("clicked", lambda _b, sp=spec: self._apply_ufw_rule("allow", sp))
            b_deny = Gtk.Button(label="Negar")
            b_deny.add_css_class("pill")
            b_deny.connect("clicked", lambda _b, sp=spec: self._apply_ufw_rule("deny", sp))
            bx.append(b_allow)
            bx.append(b_deny)
            row.add_suffix(bx)
            presets_grp.add(row)
        root.append(presets_grp)

        # 3. Add Custom Rule
        add_grp = Adw.PreferencesGroup(title=T("sec_fw_add_grp"))
        self.port_entry = Adw.EntryRow(title=T("sec_fw_port"))
        add_grp.add(self.port_entry)

        self.proto_combo = Adw.ComboRow(title=T("sec_fw_proto"))
        self.proto_combo.set_model(Gtk.StringList.new(["TCP", "UDP", "TCP + UDP"]))
        add_grp.add(self.proto_combo)

        self.act_combo = Adw.ComboRow(title=T("sec_fw_action"))
        self.act_combo.set_model(Gtk.StringList.new([T("sec_pol_allow"), "Negar", T("sec_pol_reject")]))
        add_grp.add(self.act_combo)

        add_btn_row = Adw.ActionRow(title="", subtitle="Aplica imediatamente a regra no UFW")
        btn_add = Gtk.Button(label=T("sec_fw_add_btn"), valign=Gtk.Align.CENTER)
        btn_add.add_css_class("pill")
        btn_add.add_css_class("suggested-action")
        btn_add.connect("clicked", lambda _b: self._on_add_custom_rule())
        add_btn_row.add_suffix(btn_add)
        add_grp.add(add_btn_row)
        root.append(add_grp)

        # 4. Active Rules List
        self.rules_grp = Adw.PreferencesGroup(title=T("sec_fw_rules_grp"))
        btn_sync = Gtk.Button(label="Carregar Regras (UFW)")
        btn_sync.add_css_class("flat")
        btn_sync.connect("clicked", lambda _b: self._run_helper(["ufw-snapshot"], "Regras do UFW sincronizadas"))
        self.rules_grp.set_header_suffix(btn_sync)
        root.append(self.rules_grp)

        page = self.stack.add_titled(scroll, "firewall", T("sec_tab_fw"))
        page.set_icon_name("network-wired-symbolic")

    # ------------------------------------------------------------------
    # Helpers & Refresh
    # ------------------------------------------------------------------
    def _toast(self, msg):
        self.toast_overlay.add_toast(Adw.Toast.new(msg))

    def _append_log(self, text):
        def _do():
            end = self.log_buf.get_end_iter()
            self.log_buf.insert(end, text)
            return False
        GLib.idle_add(_do)

    def _launch_cmd(self, cmd):
        if not shutil.which(cmd[0]):
            self._toast(f"{cmd[0]} não está instalado")
            return
        try:
            subprocess.Popen(cmd)
        except Exception as e:
            self._toast(f"Erro ao abrir {cmd[0]}: {e}")

    def refresh_all(self):
        self._updating_ui = True
        try:
            has_db, db_str, days_old = read_av_db_info()
            sched = read_av_schedule()
            quar = list_quarantine()
            ufw = read_ufw_state()

            # Antivirus UI
            if has_db:
                self.av_db_row.set_subtitle(f"Última atualização: {db_str}")
            else:
                self.av_db_row.set_subtitle(db_str)
            self.av_sched_row.set_selected(SCHED_KEYS.index(sched) if sched in SCHED_KEYS else 2)

            if quar:
                self.quar_row.set_subtitle(f"{len(quar)} arquivo(s) isolado(s) em ~/.clamtk/viruses")
                self.btn_quar_clear.set_sensitive(True)
            else:
                self.quar_row.set_subtitle("Nenhum arquivo em quarentena")
                self.btn_quar_clear.set_sensitive(False)

            # Firewall UI
            self.fw_switch.set_active(ufw["enabled"])
            self.fw_in_combo.set_selected(IN_POL_KEYS.index(ufw["incoming"]))
            self.fw_out_combo.set_selected(OUT_POL_KEYS.index(ufw["outgoing"]))

            # Rebuild rules rows
            for r in self._rule_rows:
                self.rules_grp.remove(r)
            self._rule_rows.clear()

            if ufw["rules"]:
                for rule in ufw["rules"]:
                    row = Adw.ActionRow(
                        title=f"#{rule['num']}  {rule['to']} — {rule['action']}",
                        subtitle=f"Origem: {rule['from']}",
                    )
                    btn_del = Gtk.Button(icon_name="user-trash-symbolic", valign=Gtk.Align.CENTER, tooltip_text=T("remove"))
                    btn_del.add_css_class("flat")
                    btn_del.connect("clicked", lambda _b, num=rule["num"]: self._run_helper(["ufw-delete", num], f"Regra #{num} removida"))
                    row.add_suffix(btn_del)
                    self.rules_grp.add(row)
                    self._rule_rows.append(row)
            else:
                empty_row = Adw.ActionRow(title=T("sec_fw_no_rules"), subtitle="Políticas padrão do UFW estão em vigor")
                self.rules_grp.add(empty_row)
                self._rule_rows.append(empty_row)

            # Overview Dashboard
            av_ok = has_db and days_old <= 14
            fw_ok = ufw["enabled"]

            self.ov_av_row.set_subtitle(
                f"ClamAV/ClamTK · Atualizado em {db_str}" if has_db else "ClamAV/ClamTK · Definições pendentes"
            )
            self._set_badge(self.ov_av_badge, av_ok, "Ativo" if av_ok else "Atualizar")

            self.ov_fw_row.set_subtitle(
                f"UFW Ativo · Entrada: {ufw['incoming'].upper()} · Saída: {ufw['outgoing'].upper()}"
                if fw_ok else "UFW Desativado — clique em Gerenciar para ativar"
            )
            self._set_badge(self.ov_fw_badge, fw_ok, "Ativo" if fw_ok else "Desativado")

            all_ok = av_ok and fw_ok
            self.hero_box.remove_css_class("sec-hero-ok")
            self.hero_box.remove_css_class("sec-hero-warn")
            self.hero_icon.remove_css_class("sec-shield-ok")
            self.hero_icon.remove_css_class("sec-shield-warn")
            if all_ok:
                self.hero_box.add_css_class("sec-hero-ok")
                self.hero_icon.add_css_class("sec-shield-ok")
                self.hero_icon.set_from_icon_name("security-high-symbolic")
                self.hero_title.set_label(T("sec_status_protected"))
                self.hero_sub.set_label(T("sec_status_sub_ok"))
            else:
                self.hero_box.add_css_class("sec-hero-warn")
                self.hero_icon.add_css_class("sec-shield-warn")
                self.hero_icon.set_from_icon_name("security-medium-symbolic")
                self.hero_title.set_label(T("sec_status_attention"))
                self.hero_sub.set_label(T("sec_status_sub_warn"))
        finally:
            self._updating_ui = False

    def _set_badge(self, lbl, ok, text):
        lbl.set_label(text)
        lbl.remove_css_class("sec-badge-ok")
        lbl.remove_css_class("sec-badge-warn")
        lbl.add_css_class("sec-badge-ok" if ok else "sec-badge-warn")

    # ------------------------------------------------------------------
    # Privileged Helper Runner
    # ------------------------------------------------------------------
    def _run_helper(self, args, success_msg, on_done=None):
        if not os.path.exists(HELPER_BIN):
            self._toast("Helper de segurança não encontrado")
            return

        def worker():
            cmd = run_privileged([HELPER_BIN] + args)
            res = subprocess.run(cmd, capture_output=True, text=True, check=False)
            out = (res.stdout or "") + (res.stderr or "")
            if out.strip():
                self._append_log(f"$ {' '.join(args)}\n{out}\n")

            def finish():
                if res.returncode == 0:
                    self._toast(success_msg)
                else:
                    self._toast(f"Falha: {res.stderr.strip()[:90] or 'operação cancelada'}")
                self.refresh_all()
                if on_done:
                    on_done(res.returncode == 0)
                return False

            GLib.idle_add(finish)

        threading.Thread(target=worker, daemon=True).start()

    # ------------------------------------------------------------------
    # Antivirus Actions
    # ------------------------------------------------------------------
    def update_virus_db(self):
        self.btn_av_update.set_sensitive(False)
        self.log_exp.set_expanded(True)
        self._append_log("=== Atualizando definições de vírus (Freshclam) ===\n")
        self._toast("Atualizando lista de definições de vírus...")

        def done(_ok):
            self.btn_av_update.set_sensitive(True)

        self._run_helper(
            ["freshclam-now"],
            "Definições de vírus atualizadas com sucesso!",
            on_done=done,
        )

    def _on_av_schedule_changed(self, combo, _pspec):
        if self._updating_ui:
            return
        idx = combo.get_selected()
        if 0 <= idx < len(SCHED_KEYS):
            mode = SCHED_KEYS[idx]
            self._run_helper(
                ["freshclam-schedule", mode],
                f"Atualização automática definida para: {combo.get_selected_item().get_string()}",
            )

    def start_quick_scan(self):
        home = os.path.expanduser("~")
        targets = [
            p for p in (
                os.path.join(home, "Downloads"),
                os.path.join(home, "Documents"),
                os.path.join(home, "Documentos"),
                os.path.join(home, "Desktop"),
                os.path.join(home, "Área de trabalho"),
            )
            if os.path.isdir(p)
        ]
        if not targets:
            targets = [home]
        self._run_scan(targets, T("sec_scan_quick"))

    def start_full_scan(self):
        self._run_scan([os.path.expanduser("~")], T("sec_scan_full"))

    def pick_custom_folder(self):
        dlg = Gtk.FileDialog(title=T("sec_scan_custom"))

        def on_picked(dialog, result):
            try:
                folder = dialog.select_folder_finish(result)
                if folder:
                    path = folder.get_path()
                    if path:
                        self._run_scan([path], f"Verificando {os.path.basename(path)}")
            except Exception:
                pass

        dlg.select_folder(self, None, on_picked)

    def _set_scan_busy(self, busy, label=""):
        self.btn_quick.set_sensitive(not busy)
        self.btn_full.set_sensitive(not busy)
        self.btn_custom.set_sensitive(not busy)
        self.scan_box.set_visible(busy)
        self.scan_status_lbl.set_label(label)
        if busy:
            if self._pulse_id is None:
                self._pulse_id = GLib.timeout_add(140, self._pulse_bar)
        else:
            if self._pulse_id is not None:
                GLib.source_remove(self._pulse_id)
                self._pulse_id = None

    def _pulse_bar(self):
        if self.scan_box.get_visible():
            self.scan_bar.pulse()
            return True
        self._pulse_id = None
        return False

    def _run_scan(self, paths, label):
        if self._scan_proc is not None:
            self._toast("Uma verificação já está em andamento")
            return
        if not shutil.which("clamscan"):
            self._toast("ClamAV (clamscan) não está instalado")
            return

        os.makedirs(QUARANTINE_DIR, exist_ok=True)
        cmd = ["clamscan", "-r", "--infected"]
        if self.auto_quar_switch.get_active():
            cmd.append(f"--move={QUARANTINE_DIR}")
        cmd.extend(paths)

        self.log_buf.set_text(f"=== {label} ===\nAlvos: {', '.join(paths)}\n")
        self.log_exp.set_expanded(True)
        self._set_scan_busy(True, f"{label}...")

        def worker():
            infected = 0
            rc = 0
            try:
                self._scan_proc = subprocess.Popen(
                    cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
                )
                for line in self._scan_proc.stdout:
                    self._append_log(line)
                    if "FOUND" in line:
                        infected += 1
                rc = self._scan_proc.wait()
            except Exception as e:
                self._append_log(f"Erro: {e}\n")
                rc = 2
            finally:
                self._scan_proc = None

            def finish():
                self._set_scan_busy(False)
                self.refresh_all()
                if rc == 0:
                    self._toast("Verificação concluída: nenhuma ameaça encontrada!")
                elif rc == 1 or infected > 0:
                    self._toast(f"Atenção: {infected} ameaça(s) detectada(s)!")
                else:
                    self._toast("Verificação interrompida ou encerrada com aviso")
                return False

            GLib.idle_add(finish)

        threading.Thread(target=worker, daemon=True).start()

    def stop_scan(self):
        if self._scan_proc is not None:
            try:
                self._scan_proc.terminate()
                self._append_log("\n--- Verificação cancelada pelo usuário ---\n")
            except Exception:
                pass

    def clear_quarantine(self):
        removed = 0
        for name in list_quarantine():
            try:
                os.remove(os.path.join(QUARANTINE_DIR, name))
                removed += 1
            except OSError:
                pass
        self._toast(f"Quarentena limpa ({removed} arquivo(s) removido(s))")
        self.refresh_all()

    # ------------------------------------------------------------------
    # Firewall (UFW) Actions
    # ------------------------------------------------------------------
    def _on_fw_toggled(self, switch, _pspec):
        if self._updating_ui:
            return
        if switch.get_active():
            self._run_helper(["ufw-enable"], "Firewall UFW ativado!")
        else:
            self._run_helper(["ufw-disable"], "Firewall UFW desativado")

    def _on_fw_in_changed(self, combo, _pspec):
        if self._updating_ui:
            return
        pol = IN_POL_KEYS[combo.get_selected()]
        self._run_helper(["ufw-policy", "incoming", pol], f"Entrada padrão definida para: {pol.upper()}")

    def _on_fw_out_changed(self, combo, _pspec):
        if self._updating_ui:
            return
        pol = OUT_POL_KEYS[combo.get_selected()]
        self._run_helper(["ufw-policy", "outgoing", pol], f"Saída padrão definida para: {pol.upper()}")

    def _apply_ufw_rule(self, action, spec):
        self._run_helper(["ufw-rule", action, spec], f"Regra UFW aplicada: {action.upper()} {spec}")

    def _on_add_custom_rule(self):
        raw_port = self.port_entry.get_text().strip()
        if not raw_port or not re.match(r"^[A-Za-z0-9:._-]+$", raw_port):
            self._toast("Digite uma porta ou serviço válido (ex: 8080, 22, http)")
            return
        proto_idx = self.proto_combo.get_selected()
        act_map = ("allow", "deny", "reject")
        act = act_map[self.act_combo.get_selected()]
        if "/" in raw_port or proto_idx == 2:
            spec = raw_port
        else:
            proto = "tcp" if proto_idx == 0 else "udp"
            spec = f"{raw_port}/{proto}"
        self.port_entry.set_text("")
        self._apply_ufw_rule(act, spec)


class SecurityApp(Adw.Application):
    def __init__(self):
        GLib.set_prgname("org.zeravos.Security")
        GLib.set_application_name(T("sec_title"))
        super().__init__(application_id="org.zeravos.Security")

    def do_activate(self):
        win = self.props.active_window
        if not win:
            Gtk.Window.set_default_icon_name("zeravos-security")
            win = SecurityWindow(self)
            win.set_icon_name("zeravos-security")
        win.present()


if __name__ == "__main__":
    SecurityApp().run(None)
