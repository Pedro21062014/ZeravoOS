#!/usr/bin/env python3
"""
ZeravoOS Keyboard Shortcuts Manager — Aplica perfis de atalhos Windows, macOS ou Linux (GNOME).
Uso:
  zeravos-shortcuts windows | macos | linux
  zeravos-shortcuts zeravos-shortcuts://windows
  zeravos-shortcuts --get
"""
import os
import subprocess
import sys

PROFILE_FILE = os.path.expanduser("~/.config/zeravos-shortcut-profile")
CUSTOM_BASE = "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings"


def gset(schema, key, val):
    subprocess.run(["gsettings", "set", schema, key, val], check=False)


def set_custom_bindings(bindings):
    """bindings: list of (slug, name, command, binding)"""
    paths = [f"{CUSTOM_BASE}/{slug}/" for slug, _, _, _ in bindings]
    paths_str = "[" + ", ".join(f"'{p}'" for p in paths) + "]"
    gset("org.gnome.settings-daemon.plugins.media-keys", "custom-keybindings", paths_str)
    for (slug, name, cmd, bind), path in zip(bindings, paths):
        schema = f"org.gnome.settings-daemon.plugins.media-keys.custom-keybinding:{path}"
        gset(schema, "name", f"'{name}'")
        gset(schema, "command", f"'{cmd}'")
        gset(schema, "binding", f"'{bind}'")


def apply_profile(profile):
    profile = profile.strip().lower()
    if profile not in ("windows", "macos", "linux"):
        return False

    wm = "org.gnome.desktop.wm.keybindings"
    sh = "org.gnome.shell.keybindings"
    mk = "org.gnome.settings-daemon.plugins.media-keys"

    if profile == "windows":
        # Free <Super>v from GNOME notification tray so Win+V opens Clipboard History
        gset(sh, "toggle-message-tray", "['<Super>n']")
        gset(sh, "show-screenshot-ui", "['<Shift><Super>s', 'Print']")
        gset(sh, "toggle-overview", "['<Super>Tab']")

        gset(wm, "close", "['<Alt>F4']")
        gset(wm, "minimize", "['<Super>Down']")
        gset(wm, "maximize", "['<Super>Up']")
        gset(wm, "show-desktop", "['<Super>d']")
        gset(wm, "panel-run-dialog", "['<Super>r', '<Alt>F2']")
        gset(wm, "switch-to-workspace-left", "['<Control><Super>Left']")
        gset(wm, "switch-to-workspace-right", "['<Control><Super>Right']")

        gset(mk, "screensaver", "['<Super>l']")
        gset(mk, "home", "['<Super>e']")
        gset(mk, "control-center", "['<Super>i']")

        set_custom_bindings([
            ("zeravos-clipboard", "ZeravoOS Clipboard History", "/usr/local/bin/zeravos-clipboard --popup", "<Super>v"),
            ("zeravos-taskmgr", "ZeravoOS Monitor do Sistema", "gnome-terminal -- htop", "<Control><Shift>Escape"),
            ("zeravos-terminal", "ZeravoOS Terminal", "gnome-terminal", "<Control><Alt>t"),
        ])

    elif profile == "macos":
        gset(sh, "toggle-message-tray", "['<Super>n']")
        gset(sh, "show-screenshot-ui", "['<Shift><Super>4', 'Print']")
        gset(sh, "toggle-overview", "['<Super>space']")

        gset(wm, "close", "['<Super>q', '<Alt>F4']")
        gset(wm, "minimize", "['<Super>m', '<Super>h']")
        gset(wm, "maximize", "['<Super>Up']")
        gset(wm, "show-desktop", "['<Super>F3']")
        gset(wm, "panel-run-dialog", "['<Alt>F2']")
        gset(wm, "switch-to-workspace-left", "['<Control>Left']")
        gset(wm, "switch-to-workspace-right", "['<Control>Right']")

        gset(mk, "screensaver", "['<Control><Super>q']")
        gset(mk, "home", "['<Shift><Super>f']")
        gset(mk, "control-center", "['<Super>comma']")

        set_custom_bindings([
            ("zeravos-clipboard", "ZeravoOS Clipboard History", "/usr/local/bin/zeravos-clipboard --popup", "<Shift><Super>v"),
            ("zeravos-terminal", "ZeravoOS Terminal", "gnome-terminal", "<Control><Alt>t"),
        ])

    else:  # linux (GNOME default)
        gset(sh, "toggle-message-tray", "['<Super>m']")
        gset(sh, "show-screenshot-ui", "['Print']")
        gset(sh, "toggle-overview", "['<Super>s']")

        gset(wm, "close", "['<Alt>F4']")
        gset(wm, "minimize", "['<Super>h']")
        gset(wm, "maximize", "['<Super>Up']")
        gset(wm, "show-desktop", "['<Control><Alt>d']")
        gset(wm, "panel-run-dialog", "['<Alt>F2']")
        gset(wm, "switch-to-workspace-left", "['<Control><Alt>Left']")
        gset(wm, "switch-to-workspace-right", "['<Control><Alt>Right']")

        gset(mk, "screensaver", "['<Super>l']")
        gset(mk, "home", "['<Super>e']")
        gset(mk, "control-center", "['<Super>i']")

        set_custom_bindings([
            ("zeravos-clipboard", "ZeravoOS Clipboard History", "/usr/local/bin/zeravos-clipboard --popup", "<Shift><Super>v"),
            ("zeravos-terminal", "ZeravoOS Terminal", "gnome-terminal", "<Control><Alt>t"),
        ])

    os.makedirs(os.path.dirname(PROFILE_FILE), exist_ok=True)
    with open(PROFILE_FILE, "w", encoding="utf-8") as f:
        f.write(profile + "\n")
    return True


def get_profile():
    if os.path.exists(PROFILE_FILE):
        try:
            p = open(PROFILE_FILE, encoding="utf-8").read().strip().lower()
            if p in ("windows", "macos", "linux"):
                return p
        except Exception:
            pass
    return "macos"


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] == "--get":
        print(get_profile())
        sys.exit(0)
    arg = sys.argv[1]
    if arg.startswith("zeravos-shortcuts://"):
        arg = arg.split("://", 1)[1].strip("/")
    ok = apply_profile(arg)
    if ok and "zeravos-shortcuts://" in sys.argv[1]:
        labels = {"windows": "Windows (Win+V, Win+E, Win+D...)", "macos": "macOS (Super+Espaço, Super+Q...)", "linux": "Linux / GNOME"}
        subprocess.run(
            ["notify-send", "-i", "input-keyboard-symbolic", "Atalhos ZeravoOS", f"Perfil aplicado: {labels.get(arg, arg)}"],
            check=False
        )
    sys.exit(0 if ok else 1)
