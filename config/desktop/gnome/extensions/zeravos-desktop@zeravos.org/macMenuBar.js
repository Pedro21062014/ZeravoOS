/**
 * ZeravoOS macOS-style Global Menu Bar (Top Panel)
 *
 * Adds [ZeravoOS] [Active App] [Arquivo] [Editar] [Visualizar] [Janela] [Ajuda]
 * to the left side of the GNOME top bar when macos-menubar is enabled.
 * All dropdowns are native PopupMenus and automatically inherit Liquid Glass.
 */
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Meta from 'gi://Meta';
import Shell from 'gi://Shell';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';

function _sendKey(combo) {
    // Dispatch shortcut to the focused X11 window after menu closes
    GLib.timeout_add(GLib.PRIORITY_DEFAULT, 120, () => {
        try {
            GLib.spawn_command_line_async(`xdotool key --clearmodifiers ${combo}`);
        } catch (_e) {}
        return GLib.SOURCE_REMOVE;
    });
}

function _launchDesktop(desktopId) {
    try {
        const app = Shell.AppSystem.get_default().lookup_app(desktopId);
        if (app) {
            app.activate();
            return;
        }
        const info = Gio.DesktopAppInfo.new(desktopId);
        if (info)
            info.launch([], null);
    } catch (_e) {}
}

function _getFocusedWin() {
    try {
        return global.display.focus_window || null;
    } catch (_e) {
        return null;
    }
}

export class MacMenuBar {
    constructor() {
        this._enabled = false;
        this._buttons = [];
        this._appLabel = null;
        this._focusId = 0;
        this._trackedWin = null;
        this._winTitleId = 0;
    }

    enable() {
        if (this._enabled)
            return;
        this._enabled = true;

        let pos = 1;
        // 1. ZeravoOS System Menu (Apple-style logo menu)
        const sysBtn = this._makeMenuBtn('zeravos-mb-sys', 'Z', true, true);
        this._addAction(sysBtn.menu, 'Sobre o ZeravoOS', () => _launchDesktop('org.gnome.Settings.desktop'));
        sysBtn.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
        this._addAction(sysBtn.menu, 'Configurações do Sistema...', () => _launchDesktop('org.gnome.Settings.desktop'));
        this._addAction(sysBtn.menu, 'Aparência & Layouts...', () => _launchDesktop('zeravos-appearance.desktop'));
        this._addAction(sysBtn.menu, 'Programas', () => _launchDesktop('org.gnome.Software.desktop'));
        sysBtn.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
        this._addAction(sysBtn.menu, 'Bloquear Tela', () => {
            try { Main.overview.hide(); Main.screenShield.lock(true); } catch (_e) {}
        });
        this._addAction(sysBtn.menu, 'Suspender', () => {
            try { GLib.spawn_command_line_async('systemctl suspend'); } catch (_e) {}
        });
        this._addAction(sysBtn.menu, 'Reiniciar...', () => {
            try { GLib.spawn_command_line_async('gnome-session-quit --reboot'); } catch (_e) {}
        });
        this._addAction(sysBtn.menu, 'Desligar...', () => {
            try { GLib.spawn_command_line_async('gnome-session-quit --power-off'); } catch (_e) {}
        });
        this._register(sysBtn, 'zeravos-mb-sys', pos++);

        // 2. Active Application Name (bold)
        const appBtn = this._makeMenuBtn('zeravos-mb-app', 'ZeravoOS', true, false);
        this._appLabel = appBtn._mbLabel;
        this._addAction(appBtn.menu, 'Nova Janela', () => {
            const win = _getFocusedWin();
            const app = win ? Shell.WindowTracker.get_default().get_window_app(win) : null;
            if (app && app.can_open_new_window())
                app.open_new_window(-1);
            else
                _sendKey('ctrl+n');
        });
        appBtn.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
        this._addAction(appBtn.menu, 'Ocultar Janela', () => {
            const win = _getFocusedWin();
            if (win) win.minimize();
        });
        this._addAction(appBtn.menu, 'Encerrar Aplicativo', () => {
            const win = _getFocusedWin();
            if (win) win.delete(global.get_current_time());
        });
        this._register(appBtn, 'zeravos-mb-app', pos++);

        // 3. Arquivo (File)
        const fileBtn = this._makeMenuBtn('zeravos-mb-file', 'Arquivo', false, false);
        this._addAction(fileBtn.menu, 'Nova Janela', () => _sendKey('ctrl+n'), 'Ctrl+N');
        this._addAction(fileBtn.menu, 'Nova Aba', () => _sendKey('ctrl+t'), 'Ctrl+T');
        this._addAction(fileBtn.menu, 'Abrir...', () => _sendKey('ctrl+o'), 'Ctrl+O');
        fileBtn.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
        this._addAction(fileBtn.menu, 'Salvar', () => _sendKey('ctrl+s'), 'Ctrl+S');
        this._addAction(fileBtn.menu, 'Imprimir...', () => _sendKey('ctrl+p'), 'Ctrl+P');
        fileBtn.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
        this._addAction(fileBtn.menu, 'Fechar Janela', () => {
            const win = _getFocusedWin();
            if (win) win.delete(global.get_current_time());
        }, 'Ctrl+W');
        this._register(fileBtn, 'zeravos-mb-file', pos++);

        // 4. Editar (Edit)
        const editBtn = this._makeMenuBtn('zeravos-mb-edit', 'Editar', false, false);
        this._addAction(editBtn.menu, 'Desfazer', () => _sendKey('ctrl+z'), 'Ctrl+Z');
        this._addAction(editBtn.menu, 'Refazer', () => _sendKey('ctrl+shift+z'), '⇧Ctrl+Z');
        editBtn.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
        this._addAction(editBtn.menu, 'Recortar', () => _sendKey('ctrl+x'), 'Ctrl+X');
        this._addAction(editBtn.menu, 'Copiar', () => _sendKey('ctrl+c'), 'Ctrl+C');
        this._addAction(editBtn.menu, 'Colar', () => _sendKey('ctrl+v'), 'Ctrl+V');
        this._addAction(editBtn.menu, 'Selecionar Tudo', () => _sendKey('ctrl+a'), 'Ctrl+A');
        editBtn.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
        this._addAction(editBtn.menu, 'Histórico de Cópias', () => {
            try { GLib.spawn_command_line_async('/usr/local/bin/zeravos-clipboard --popup'); } catch (_e) {}
        });
        this._register(editBtn, 'zeravos-mb-edit', pos++);

        // 5. Visualizar (View)
        const viewBtn = this._makeMenuBtn('zeravos-mb-view', 'Visualizar', false, false);
        this._addAction(viewBtn.menu, 'Aumentar Zoom', () => _sendKey('ctrl+plus'), 'Ctrl++');
        this._addAction(viewBtn.menu, 'Diminuir Zoom', () => _sendKey('ctrl+minus'), 'Ctrl+-');
        this._addAction(viewBtn.menu, 'Tamanho Real', () => _sendKey('ctrl+0'), 'Ctrl+0');
        viewBtn.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
        this._addAction(viewBtn.menu, 'Alternar Tela Cheia', () => {
            const win = _getFocusedWin();
            if (win) {
                if (win.is_fullscreen())
                    win.unmake_fullscreen();
                else
                    win.make_fullscreen();
            } else {
                _sendKey('F11');
            }
        }, 'F11');
        this._register(viewBtn, 'zeravos-mb-view', pos++);

        // 6. Janela (Window)
        const winBtn = this._makeMenuBtn('zeravos-mb-win', 'Janela', false, false);
        this._addAction(winBtn.menu, 'Minimizar', () => {
            const win = _getFocusedWin();
            if (win) win.minimize();
        });
        this._addAction(winBtn.menu, 'Maximizar / Restaurar', () => {
            const win = _getFocusedWin();
            if (!win) return;
            if (win.get_maximized())
                win.unmaximize(Meta.MaximizeFlags.BOTH);
            else
                win.maximize(Meta.MaximizeFlags.BOTH);
        });
        winBtn.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
        this._addAction(winBtn.menu, 'Dividir à Esquerda', () => this._tileFocused(0, 0.5));
        this._addAction(winBtn.menu, 'Dividir à Direita', () => this._tileFocused(0.5, 0.5));
        this._addAction(winBtn.menu, 'Centralizar Janela', () => this._centerFocused());
        this._register(winBtn, 'zeravos-mb-win', pos++);

        // 7. Ajuda (Help)
        const helpBtn = this._makeMenuBtn('zeravos-mb-help', 'Ajuda', false, false);
        this._addAction(helpBtn.menu, 'Personalizar Aparência', () => _launchDesktop('zeravos-appearance.desktop'));
        this._addAction(helpBtn.menu, 'Atualizações do Sistema', () => _launchDesktop('zeravos-system-updater.desktop'));
        this._addAction(helpBtn.menu, 'ZeravoOS Hello (Segurança)', () => _launchDesktop('zeravos-hello.desktop'));
        this._register(helpBtn, 'zeravos-mb-help', pos++);

        this._focusId = global.display.connect('notify::focus-window', () => this._updateActiveApp());
        this._updateActiveApp();
    }

    _makeMenuBtn(name, text, bold, isLogo) {
        const btn = new PanelMenu.Button(0.0, name, false);
        btn.add_style_class_name('zeravos-menubar-btn');
        const lbl = new St.Label({
            text,
            y_align: Clutter.ActorAlign.CENTER,
            style_class: isLogo
                ? 'zeravos-menubar-logo'
                : (bold ? 'zeravos-menubar-app' : 'zeravos-menubar-item'),
        });
        btn.add_child(lbl);
        btn._mbLabel = lbl;
        return btn;
    }

    _addAction(menu, label, callback, shortcut = null) {
        const item = new PopupMenu.PopupMenuItem(label);
        if (shortcut) {
            const sc = new St.Label({
                text: shortcut,
                y_align: Clutter.ActorAlign.CENTER,
                x_expand: true,
                x_align: Clutter.ActorAlign.END,
                style: 'font-size: 11px; opacity: 0.58; margin-left: 18px;',
            });
            item.add_child(sc);
        }
        item.connect('activate', () => {
            try { callback(); } catch (_e) {}
        });
        menu.addMenuItem(item);
        return item;
    }

    _register(btn, role, pos) {
        Main.panel.addToStatusArea(role, btn, pos, 'left');
        this._buttons.push({btn, role});
    }

    _tileFocused(fx, fw) {
        const win = _getFocusedWin();
        if (!win) return;
        try {
            const wa = Main.layoutManager.getWorkAreaForMonitor(win.get_monitor());
            if (!wa) return;
            if (win.get_maximized())
                win.unmaximize(Meta.MaximizeFlags.BOTH);
            win.move_resize_frame(
                true,
                Math.round(wa.x + wa.width * fx),
                wa.y,
                Math.round(wa.width * fw),
                wa.height
            );
        } catch (_e) {}
    }

    _centerFocused() {
        const win = _getFocusedWin();
        if (!win) return;
        try {
            const wa = Main.layoutManager.getWorkAreaForMonitor(win.get_monitor());
            const r = win.get_frame_rect();
            if (!wa || !r) return;
            if (win.get_maximized())
                win.unmaximize(Meta.MaximizeFlags.BOTH);
            const tx = Math.round(wa.x + (wa.width - r.width) / 2);
            const ty = Math.round(wa.y + (wa.height - r.height) / 2);
            win.move_frame(true, tx, ty);
        } catch (_e) {}
    }

    _updateActiveApp() {
        if (!this._appLabel)
            return;
        try {
            const win = _getFocusedWin();
            if (!win) {
                this._appLabel.set_text('ZeravoOS');
                return;
            }
            const app = Shell.WindowTracker.get_default().get_window_app(win);
            let name = app?.get_name?.() || win.get_wm_class?.() || 'ZeravoOS';
            if (name.length > 22)
                name = name.slice(0, 20) + '…';
            this._appLabel.set_text(name);
        } catch (_e) {
            this._appLabel.set_text('ZeravoOS');
        }
    }

    disable() {
        if (!this._enabled)
            return;
        this._enabled = false;
        if (this._focusId) {
            try { global.display.disconnect(this._focusId); } catch (_e) {}
            this._focusId = 0;
        }
        for (const {btn} of this._buttons) {
            try { btn.destroy(); } catch (_e) {}
        }
        this._buttons = [];
        this._appLabel = null;
    }
}
