#!/usr/bin/env python3
"""
ZeravoOS Clipboard History — Histórico da Área de Transferência (Textos e Imagens).
Uso:
  zeravos-clipboard --daemon   Inicia o monitor em segundo plano
  zeravos-clipboard --popup    Abre a janela flutuante de histórico (padrão)
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import gi

CACHE_DIR = os.path.expanduser("~/.cache/zeravos-clipboard")
IMG_DIR = os.path.join(CACHE_DIR, "images")
HISTORY_FILE = os.path.join(CACHE_DIR, "history.json")
MAX_ITEMS = 40


def ensure_dirs():
    os.makedirs(IMG_DIR, exist_ok=True)


def load_history():
    ensure_dirs()
    if not os.path.exists(HISTORY_FILE):
        return []
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except Exception:
        return []


def save_history(items):
    ensure_dirs()
    items = items[:MAX_ITEMS]
    tmp = HISTORY_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)
    os.replace(tmp, HISTORY_FILE)

    # Clean up orphan images
    keep = {os.path.basename(it.get("path", "")) for it in items if it.get("type") == "image"}
    try:
        for fn in os.listdir(IMG_DIR):
            if fn not in keep:
                try:
                    os.remove(os.path.join(IMG_DIR, fn))
                except OSError:
                    pass
    except OSError:
        pass


def get_clipboard_targets():
    try:
        res = subprocess.run(
            ["xclip", "-selection", "clipboard", "-o", "-t", "TARGETS"],
            capture_output=True, text=True, timeout=0.6, check=False
        )
        if res.returncode == 0:
            return set(line.strip() for line in res.stdout.splitlines() if line.strip())
    except Exception:
        pass
    return set()


def read_clipboard_bytes(target):
    try:
        res = subprocess.run(
            ["xclip", "-selection", "clipboard", "-o", "-t", target],
            capture_output=True, timeout=1.5, check=False
        )
        if res.returncode == 0 and res.stdout:
            return res.stdout
    except Exception:
        pass
    return None


def write_clipboard_item(item):
    """Copy item back to X11 clipboard via xclip (forked so clipboard persists)."""
    if item.get("type") == "image":
        path = item.get("path", "")
        if not path or not os.path.exists(path):
            return False
        with open(path, "rb") as f:
            proc = subprocess.Popen(
                ["xclip", "-selection", "clipboard", "-t", "image/png", "-i"],
                stdin=f, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
            proc.wait(timeout=2)
        return True
    else:
        txt = item.get("text", "")
        proc = subprocess.Popen(
            ["xclip", "-selection", "clipboard", "-i"],
            stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
        proc.communicate(input=txt.encode("utf-8"), timeout=2)
        return True


def run_daemon():
    import signal
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    signal.signal(signal.SIGINT, lambda *_: sys.exit(0))
    ensure_dirs()
    last_hash = None
    existing = load_history()
    if existing:
        last_hash = existing[0].get("hash")

    while True:
        try:
            targets = get_clipboard_targets()
            if "image/png" in targets:
                raw = read_clipboard_bytes("image/png")
                if raw and len(raw) > 16:
                    h = hashlib.sha256(raw).hexdigest()[:20]
                    if h != last_hash:
                        last_hash = h
                        img_path = os.path.join(IMG_DIR, f"{h}.png")
                        with open(img_path, "wb") as f:
                            f.write(raw)
                        items = [it for it in load_history() if it.get("hash") != h]
                        items.insert(0, {
                            "type": "image",
                            "path": img_path,
                            "hash": h,
                            "ts": time.strftime("%H:%M"),
                        })
                        save_history(items)
            elif "UTF8_STRING" in targets or "text/plain" in targets or "STRING" in targets:
                tgt = "UTF8_STRING" if "UTF8_STRING" in targets else ("text/plain" if "text/plain" in targets else "STRING")
                raw = read_clipboard_bytes(tgt)
                if raw:
                    txt = raw.decode("utf-8", errors="replace")
                    if txt.strip():
                        h = hashlib.sha256(txt.encode("utf-8")).hexdigest()[:20]
                        if h != last_hash:
                            last_hash = h
                            items = [it for it in load_history() if it.get("hash") != h]
                            items.insert(0, {
                                "type": "text",
                                "text": txt[:20000],
                                "hash": h,
                                "ts": time.strftime("%H:%M"),
                            })
                            save_history(items)
        except Exception:
            pass
        time.sleep(0.45)


def run_popup():
    sys.path.insert(0, "/usr/local/lib/zeravos")
    from i18n import T
    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    from gi.repository import Gtk, Adw, Gdk, GLib

    CSS = """
    .clip-card {
        border-radius: 12px;
        padding: 10px 12px;
        background-color: alpha(@card_bg_color, 0.85);
        border: 1px solid alpha(@borders, 0.55);
        transition: all 120ms ease;
    }
    .clip-card:hover {
        border-color: alpha(#0a84ff, 0.85);
        background-color: alpha(#0a84ff, 0.12);
    }
    .clip-thumb {
        border-radius: 8px;
    }
    """

    class ClipboardWindow(Adw.ApplicationWindow):
        def __init__(self, app):
            super().__init__(application=app, title=T("clip_title"))
            self.set_icon_name("zeravos-clipboard")
            self.set_default_size(430, 540)
            self.set_resizable(True)

            provider = Gtk.CssProvider()
            provider.load_from_string(CSS)
            Gtk.StyleContext.add_provider_for_display(
                Gdk.Display.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
            )

            key_ctrl = Gtk.EventControllerKey()
            key_ctrl.connect("key-pressed", self._on_key)
            self.add_controller(key_ctrl)

            toolbar = Adw.ToolbarView()
            self.set_content(toolbar)

            header = Adw.HeaderBar()
            btn_clear = Gtk.Button(icon_name="user-trash-symbolic", tooltip_text=T("clip_clear"))
            btn_clear.add_css_class("flat")
            btn_clear.connect("clicked", self._clear_all)
            header.pack_start(btn_clear)
            toolbar.add_top_bar(header)

            outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
            outer.set_margin_top(8)
            outer.set_margin_bottom(12)
            outer.set_margin_start(12)
            outer.set_margin_end(12)
            toolbar.set_content(outer)

            self.search = Gtk.SearchEntry(placeholder_text=T("clip_search"))
            self.search.connect("search-changed", lambda _e: self._render())
            outer.append(self.search)

            scroll = Gtk.ScrolledWindow(vexpand=True)
            outer.append(scroll)

            self.list_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            scroll.set_child(self.list_box)

            self.items = load_history()
            self._render()

        def _on_key(self, _ctrl, keyval, _keycode, _state):
            if keyval == Gdk.KEY_Escape:
                self.close()
                return True
            return False

        def _clear_all(self, _btn):
            save_history([])
            self.items = []
            self._render()

        def _delete_item(self, item_hash):
            self.items = [it for it in self.items if it.get("hash") != item_hash]
            save_history(self.items)
            self._render()

        def _select_and_paste(self, item):
            write_clipboard_item(item)
            self.close()
            if shutil.which("xdotool"):
                subprocess.Popen(
                    ["sh", "-c", "sleep 0.14 && xdotool key --clearmodifiers ctrl+v"],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
                )

        def _render(self):
            child = self.list_box.get_first_child()
            while child:
                nxt = child.get_next_sibling()
                self.list_box.remove(child)
                child = nxt

            q = (self.search.get_text() or "").strip().lower()
            shown = 0
            for item in self.items:
                itype = item.get("type", "text")
                if itype == "text":
                    txt = item.get("text", "")
                    if q and q not in txt.lower():
                        continue
                else:
                    if q and q not in "imagem image foto captura screenshot":
                        continue

                shown += 1
                row_wrap = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
                row_wrap.add_css_class("clip-card")

                click_btn = Gtk.Button(hexpand=True)
                click_btn.add_css_class("flat")
                click_btn.connect("clicked", lambda _b, it=item: self._select_and_paste(it))

                content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
                if itype == "image":
                    path = item.get("path", "")
                    if os.path.exists(path):
                        pic = Gtk.Picture.new_for_filename(path)
                        pic.set_content_fit(Gtk.ContentFit.CONTAIN)
                        pic.set_size_request(-1, 110)
                        pic.add_css_class("clip-thumb")
                        content.append(pic)
                    meta = Gtk.Label(label=T("clip_img_meta", ts=item.get("ts", "")), xalign=0)
                    meta.add_css_class("caption")
                    meta.add_css_class("dim-label")
                    content.append(meta)
                else:
                    snippet = " ".join(item.get("text", "").strip().splitlines())[:180]
                    lbl = Gtk.Label(label=snippet, xalign=0, wrap=True, lines=3)
                    lbl.set_max_width_chars(44)
                    content.append(lbl)
                    meta = Gtk.Label(label=T("clip_txt_meta", ts=item.get("ts", "")), xalign=0)
                    meta.add_css_class("caption")
                    meta.add_css_class("dim-label")
                    content.append(meta)

                click_btn.set_child(content)
                row_wrap.append(click_btn)

                del_btn = Gtk.Button(icon_name="window-close-symbolic", valign=Gtk.Align.START, tooltip_text=T("remove"))
                del_btn.add_css_class("flat")
                del_btn.add_css_class("circular")
                del_btn.connect("clicked", lambda _b, h=item.get("hash"): self._delete_item(h))
                row_wrap.append(del_btn)

                self.list_box.append(row_wrap)

            if shown == 0:
                empty = Adw.StatusPage(
                    icon_name="edit-paste-symbolic",
                    title=T("clip_empty"),
                    description=T("clip_empty_desc")
                )
                self.list_box.append(empty)

    class ClipboardApp(Adw.Application):
        def __init__(self):
            GLib.set_prgname("org.zeravos.Clipboard")
            GLib.set_application_name(T("clip_title"))
            super().__init__(application_id="org.zeravos.Clipboard")

        def do_activate(self):
            win = self.props.active_window
            if win:
                win.close()
                return
            Gtk.Window.set_default_icon_name("zeravos-clipboard")
            win = ClipboardWindow(self)
            win.set_icon_name("zeravos-clipboard")
            win.present()

    ClipboardApp().run(None)


if __name__ == "__main__":
    if "--daemon" in sys.argv:
        run_daemon()
    else:
        run_popup()
