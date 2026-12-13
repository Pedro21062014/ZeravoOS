/**
 * ZeravoOS Start Menu (Zorin OS / Windows-style categorized menu)
 *
 * - Dynamic categories: only categories that actually have installed apps appear
 *   (new categories appear automatically when the user installs apps in them).
 * - Modern two-column rounded panel matching Zorin OS aesthetics, with full
 *   Dark/Light mode and Liquid Glass integration.
 */
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Pango from 'gi://Pango';
import Shell from 'gi://Shell';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

const CATEGORIES = [
    {id: 'Utility',     label: 'Acessórios',             icon: 'applications-accessories', keys: ['Utility', 'Accessibility']},
    {id: 'Development', label: 'Desenvolvimento',        icon: 'applications-development', keys: ['Development']},
    {id: 'Education',   label: 'Educação',               icon: 'applications-science',     keys: ['Education', 'Science']},
    {id: 'Office',      label: 'Escritório',             icon: 'applications-office',      keys: ['Office']},
    {id: 'System',      label: 'Ferramentas de sistema', icon: 'applications-system',      keys: ['System', 'Settings', 'Monitor']},
    {id: 'Graphics',    label: 'Gráficos',               icon: 'applications-graphics',    keys: ['Graphics']},
    {id: 'Network',     label: 'Internet',               icon: 'applications-internet',    keys: ['Network', 'WebBrowser']},
    {id: 'Game',        label: 'Jogos',                  icon: 'applications-games',       keys: ['Game']},
    {id: 'AudioVideo',  label: 'Multimídia',             icon: 'applications-multimedia',  keys: ['AudioVideo', 'Audio', 'Video']},
    {id: 'Other',       label: 'Outros',                 icon: 'applications-other',       keys: []},
];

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

function _openDir(dirPath) {
    try {
        if (!dirPath) return;
        const uri = GLib.filename_to_uri(dirPath, null);
        Gio.AppInfo.launch_default_for_uri(uri, null);
    } catch (_e) {
        try { GLib.spawn_command_line_async(`xdg-open "${dirPath}"`); } catch (_e2) {}
    }
}

function _displayUserName() {
    try {
        const real = (GLib.get_real_name() || '').split(',')[0].trim();
        if (real && real !== 'Unknown')
            return real;
        const user = (GLib.get_user_name() || 'ZeravoOS').trim();
        return user.charAt(0).toUpperCase() + user.slice(1);
    } catch (_e) {
        return 'ZeravoOS';
    }
}

export class ZorinStartMenu {
    constructor(extension) {
        this._ext = extension;
        this._enabled = false;
        this._isOpen = false;
        this._box = null;
        this._backdrop = null;
        this._listBox = null;
        this._searchEntry = null;
        this._allAppsBtn = null;
        this._origShowApps = null;
        this._origOverviewShow = null;
        this._origToggleApps = null;
        this._controlsRef = null;
        this._keyPressId = 0;
        this._cachedApps = [];
        this._currentView = 'categories';
    }

    get isOpen() {
        return this._isOpen;
    }

    enable() {
        if (this._enabled)
            return;
        this._enabled = true;
        const self = this;

        if (!this._origShowApps && Main.overview?.showApps) {
            this._origShowApps = Main.overview.showApps.bind(Main.overview);
            Main.overview.showApps = function () {
                if (self._enabled) {
                    self.toggle();
                    return;
                }
                return self._origShowApps();
            };
        }

        if (!this._origOverviewShow && Main.overview?.show) {
            this._origOverviewShow = Main.overview.show.bind(Main.overview);
            Main.overview.show = function (state) {
                if (self._enabled && state === 2) {
                    self.toggle();
                    return;
                }
                return self._origOverviewShow(state);
            };
        }

        const controls = Main.overview?._overview?._controls || Main.overview?._overview?.controls;
        if (controls && !this._origToggleApps && typeof controls._toggleAppsPage === 'function') {
            this._controlsRef = controls;
            this._origToggleApps = controls._toggleAppsPage.bind(controls);
            controls._toggleAppsPage = function () {
                if (self._enabled) {
                    self.toggle();
                    return;
                }
                return self._origToggleApps();
            };
        }
    }

    disable() {
        this.close();
        if (this._origShowApps && Main.overview) {
            Main.overview.showApps = this._origShowApps;
            this._origShowApps = null;
        }
        if (this._origOverviewShow && Main.overview) {
            Main.overview.show = this._origOverviewShow;
            this._origOverviewShow = null;
        }
        if (this._origToggleApps && this._controlsRef) {
            this._controlsRef._toggleAppsPage = this._origToggleApps;
            this._origToggleApps = null;
            this._controlsRef = null;
        }
        this._enabled = false;
    }

    toggle() {
        if (this._isOpen)
            this.close();
        else
            this.open();
    }

    _isDark() {
        try {
            const scheme = this._ext?._ifaceSettings?.get_string('color-scheme') || 'prefer-dark';
            return scheme.includes('dark');
        } catch (_e) {
            return true;
        }
    }

    _loadApps() {
        const apps = [];
        try {
            const infos = Gio.AppInfo.get_all();
            for (const info of infos) {
                if (!info || !info.should_show())
                    continue;
                const name = info.get_display_name() || info.get_name();
                if (!name)
                    continue;
                const catsStr = info.get_categories?.() || '';
                const cats = catsStr.split(';').filter(Boolean);
                apps.push({
                    info,
                    name,
                    desc: info.get_description?.() || '',
                    icon: info.get_icon?.(),
                    cats,
                });
            }
        } catch (_e) {}
        apps.sort((a, b) => a.name.localeCompare(b.name));
        this._cachedApps = apps;
    }

    _appsForCategory(catDef) {
        if (catDef.id === 'Other') {
            const known = new Set(CATEGORIES.flatMap(c => c.keys));
            return this._cachedApps.filter(a => !a.cats.some(k => known.has(k)));
        }
        return this._cachedApps.filter(a => a.cats.some(k => catDef.keys.includes(k)));
    }

    open() {
        if (this._isOpen)
            return;
        this._isOpen = true;
        this._loadApps();

        const isDark = this._isDark();
        const glassOn = !!this._ext?._liquidGlass?.enabled;

        const monitor = Main.layoutManager.primaryMonitor || Main.layoutManager.monitors[0];
        this._backdrop = new St.Widget({
            reactive: true,
            x: monitor ? monitor.x : 0,
            y: monitor ? monitor.y : 0,
            width: monitor ? monitor.width : global.stage.width,
            height: monitor ? monitor.height : global.stage.height,
        });
        this._backdrop.connect('button-press-event', () => {
            this.close();
            return Clutter.EVENT_STOP;
        });
        Main.layoutManager.addChrome(this._backdrop, {
            affectsInputRegion: true,
            affectsStruts: false,
            trackFullscreen: false,
        });

        const baseClass = isDark
            ? 'zeravos-startmenu zeravos-startmenu-dark'
            : 'zeravos-startmenu zeravos-startmenu-light';
        this._box = new St.BoxLayout({
            vertical: false,
            reactive: true,
            style_class: baseClass,
        });

        // --- LEFT COLUMN: Dynamic Categories / Apps + "Todos os aplicativos" + Search ---
        const leftCol = new St.BoxLayout({
            vertical: true,
            style_class: 'zeravos-startmenu-left',
        });

        const scroll = new St.ScrollView({
            style_class: 'zeravos-startmenu-scroll',
            hscrollbar_policy: St.PolicyType.NEVER,
            vscrollbar_policy: St.PolicyType.AUTOMATIC,
            x_expand: true,
            y_expand: true,
        });
        this._listBox = new St.BoxLayout({
            vertical: true,
            style_class: 'zeravos-startmenu-list',
            x_expand: true,
        });
        scroll.set_child(this._listBox);
        leftCol.add_child(scroll);

        // "Todos os aplicativos" button
        this._allAppsBtn = new St.Button({
            style_class: 'zeravos-startmenu-allapps',
            x_expand: true,
            x_align: Clutter.ActorAlign.FILL,
            reactive: true,
            can_focus: true,
        });
        const allRow = new St.BoxLayout({
            vertical: false,
            style: 'spacing: 12px;',
            x_expand: true,
            x_align: Clutter.ActorAlign.START,
        });
        allRow.add_child(new St.Icon({
            icon_name: 'view-app-grid-symbolic',
            icon_size: 20,
            y_align: Clutter.ActorAlign.CENTER,
        }));
        allRow.add_child(new St.Label({
            text: 'Todos os aplicativos',
            y_align: Clutter.ActorAlign.CENTER,
            style: 'font-size: 13.5px; font-weight: 500;',
        }));
        this._allAppsBtn.set_child(allRow);
        this._allAppsBtn.connect('clicked', () => {
            if (this._currentView === 'all')
                this._showCategories();
            else
                this._showAppList('Todos os aplicativos', this._cachedApps, 'all');
        });
        leftCol.add_child(this._allAppsBtn);

        // Search Entry at bottom-left
        this._searchEntry = new St.Entry({
            style_class: 'zeravos-startmenu-search',
            hint_text: 'Digite para pesquisar',
            can_focus: true,
            x_expand: true,
        });
        this._searchEntry.set_primary_icon(new St.Icon({
            icon_name: 'edit-find-symbolic',
            icon_size: 16,
            style: 'opacity: 0.65; margin-right: 6px;',
        }));
        this._searchEntry.clutter_text.connect('text-changed', () => {
            const q = (this._searchEntry.get_text() || '').trim().toLowerCase();
            if (!q) {
                this._showCategories();
            } else {
                const matches = this._cachedApps.filter(
                    a => a.name.toLowerCase().includes(q) || a.desc.toLowerCase().includes(q)
                );
                this._showAppList(`Resultados (${matches.length})`, matches, 'search');
            }
        });
        this._searchEntry.clutter_text.connect('activate', () => {
            const q = (this._searchEntry.get_text() || '').trim().toLowerCase();
            if (!q) return;
            const first = this._cachedApps.find(
                a => a.name.toLowerCase().includes(q) || a.desc.toLowerCase().includes(q)
            );
            if (first)
                this._launchApp(first.info);
        });
        leftCol.add_child(this._searchEntry);

        // Vertical divider
        const vdiv = new St.Widget({style_class: 'zeravos-startmenu-vdiv'});

        // --- RIGHT COLUMN: User + Places + System Apps + Power ---
        const rightCol = new St.BoxLayout({
            vertical: true,
            style_class: 'zeravos-startmenu-right',
        });

        // User header with circular avatar badge showing user initial
        const userName = _displayUserName();
        const initial = (userName.charAt(0) || 'Z').toUpperCase();
        const userRow = new St.BoxLayout({vertical: false, style_class: 'zeravos-startmenu-user'});
        const avatarBin = new St.Bin({
            style_class: 'zeravos-startmenu-avatar',
            y_align: Clutter.ActorAlign.CENTER,
            child: new St.Label({
                text: initial,
                x_align: Clutter.ActorAlign.CENTER,
                y_align: Clutter.ActorAlign.CENTER,
                style: 'font-size: 15px; font-weight: 700; color: #ffffff;',
            }),
        });
        userRow.add_child(avatarBin);
        userRow.add_child(new St.Label({
            text: userName,
            y_align: Clutter.ActorAlign.CENTER,
            style: 'font-size: 14.5px; font-weight: 600;',
        }));
        rightCol.add_child(userRow);
        rightCol.add_child(new St.Widget({style_class: 'zeravos-startmenu-hdiv'}));

        // Personal folders
        const home = GLib.get_home_dir();
        const places = [
            ['Pasta pessoal',    'user-home-symbolic',        home],
            ['Área de trabalho', 'user-desktop-symbolic',     GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DESKTOP) || `${home}/Desktop`],
            ['Documentos',       'folder-documents-symbolic', GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOCUMENTS) || `${home}/Documents`],
            ['Downloads',        'folder-download-symbolic',  GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD) || `${home}/Downloads`],
            ['Músicas',          'folder-music-symbolic',     GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_MUSIC) || `${home}/Music`],
            ['Imagens',          'folder-pictures-symbolic',  GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_PICTURES) || `${home}/Pictures`],
            ['Vídeos',           'folder-videos-symbolic',    GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_VIDEOS) || `${home}/Videos`],
        ];
        for (const [label, iconName, dirPath] of places) {
            rightCol.add_child(this._makePlaceBtn(label, iconName, () => {
                this.close();
                _openDir(dirPath);
            }));
        }

        rightCol.add_child(new St.Widget({style_class: 'zeravos-startmenu-hdiv'}));

        // System shortcuts
        const sysShortcuts = [
            ['Programas',          'system-software-install-symbolic',   'org.gnome.Software.desktop'],
            ['Configurações',      'preferences-system-symbolic',        'org.gnome.Settings.desktop'],
            ['ZeravoOS Aparência', 'preferences-desktop-theme-symbolic', 'zeravos-appearance.desktop'],
        ];
        for (const [label, iconName, desktopId] of sysShortcuts) {
            rightCol.add_child(this._makePlaceBtn(label, iconName, () => {
                this.close();
                _launchDesktop(desktopId);
            }));
        }

        rightCol.add_child(new St.Widget({y_expand: true}));
        rightCol.add_child(new St.Widget({style_class: 'zeravos-startmenu-hdiv'}));

        // Power bar (Logout, Lock, Power Off)
        const powerRow = new St.BoxLayout({
            vertical: false,
            style_class: 'zeravos-startmenu-power',
            x_expand: true,
        });
        const powerBtns = [
            ['system-log-out-symbolic',     'Encerrar Sessão', () => GLib.spawn_command_line_async('gnome-session-quit --logout')],
            ['system-lock-screen-symbolic', 'Bloquear Tela',   () => Main.screenShield.lock(true)],
            ['system-shutdown-symbolic',    'Desligar',        () => GLib.spawn_command_line_async('gnome-session-quit --power-off')],
        ];
        for (const [iconName, tip, fn] of powerBtns) {
            const pb = new St.Button({
                style_class: 'zeravos-startmenu-power-btn',
                x_expand: true,
                reactive: true,
                can_focus: true,
                accessible_name: tip,
            });
            pb.set_child(new St.Icon({icon_name: iconName, icon_size: 18}));
            pb.connect('clicked', () => {
                this.close();
                try { fn(); } catch (_e) {}
            });
            powerRow.add_child(pb);
        }
        rightCol.add_child(powerRow);

        this._box.add_child(leftCol);
        this._box.add_child(vdiv);
        this._box.add_child(rightCol);

        this._showCategories();

        Main.layoutManager.addChrome(this._box, {
            affectsInputRegion: true,
            affectsStruts: false,
            trackFullscreen: false,
        });

        const menuW = 544;
        const menuH = 556;
        this._box.set_size(menuW, menuH);

        // Anchor directly above the Apps button (or beside it when Dock is on the left)
        const monX = monitor ? monitor.x : 0;
        const monY = monitor ? monitor.y : 0;
        const monW = monitor ? monitor.width : global.stage.width;
        const monH = monitor ? monitor.height : global.stage.height;

        let mx = monX + Math.round((monW - menuW) / 2);
        let my = monY + monH - menuH - 64;

        try {
            const d2dExt = Main.extensionManager.lookup('dash2dock-lite@icedman.github.com');
            const docks = d2dExt?.stateObj?.docks;
            const dock = docks?.[0];
            const appsBtn = dock?.dash?._showAppsIcon;
            if (appsBtn && appsBtn.mapped) {
                const [bx, by] = appsBtn.get_transformed_position();
                const [bw, bh] = appsBtn.get_transformed_size();
                let loc = 0;
                try {
                    if (this._ext?._d2dSettings)
                        loc = this._ext._d2dSettings.get_int('dock-location');
                } catch (_e) {}

                if (Number.isFinite(bx) && Number.isFinite(by) && bw > 0 && bh > 0) {
                    if (loc === 1) {
                        // Left sidebar -> open to the right of the Apps button
                        mx = bx + bw + 14;
                        my = by + bh / 2 - menuH / 2;
                    } else {
                        // Bottom taskbar / dock -> open directly centered above the Apps button
                        mx = bx + bw / 2 - menuW / 2;
                        my = by - menuH - 16;
                    }
                }
            }
        } catch (_e) {}

        mx = Math.max(monX + 12, Math.min(mx, monX + monW - menuW - 12));
        my = Math.max(monY + 36, Math.min(my, monY + monH - menuH - 12));
        this._box.set_position(Math.round(mx), Math.round(my));

        if (glassOn) {
            this._ext._liquidGlass.attach(this._box, {
                radius: 20,
                bezel: 18,
                refract: 0.88,
                tintBoost: 0.40,
                transparentHost: true,
            });
        }

        this._keyPressId = global.stage.connect('key-press-event', (_actor, ev) => {
            if (ev.get_key_symbol() === Clutter.KEY_Escape) {
                this.close();
                return Clutter.EVENT_STOP;
            }
            return Clutter.EVENT_PROPAGATE;
        });

        GLib.idle_add(GLib.PRIORITY_DEFAULT_IDLE, () => {
            try { this._searchEntry?.grab_key_focus(); } catch (_e) {}
            return GLib.SOURCE_REMOVE;
        });

        if (Main.layoutManager._queueUpdateRegions)
            Main.layoutManager._queueUpdateRegions();
    }

    _makePlaceBtn(label, iconName, onClick) {
        const btn = new St.Button({
            style_class: 'zeravos-startmenu-place-btn',
            x_expand: true,
            x_align: Clutter.ActorAlign.FILL,
            reactive: true,
            can_focus: true,
        });
        const row = new St.BoxLayout({
            vertical: false,
            style: 'spacing: 12px;',
            x_expand: true,
            x_align: Clutter.ActorAlign.START,
        });
        row.add_child(new St.Icon({
            icon_name: iconName,
            icon_size: 16,
            y_align: Clutter.ActorAlign.CENTER,
        }));
        const lbl = new St.Label({
            text: label,
            y_align: Clutter.ActorAlign.CENTER,
            x_align: Clutter.ActorAlign.START,
            x_expand: true,
        });
        lbl.clutter_text.set_ellipsize(Pango.EllipsizeMode.END);
        row.add_child(lbl);
        btn.set_child(row);
        btn.connect('clicked', onClick);
        return btn;
    }

    _showCategories() {
        if (!this._listBox)
            return;
        this._currentView = 'categories';
        this._listBox.destroy_all_children();

        // Only display categories that currently have at least 1 installed app
        for (const cat of CATEGORIES) {
            const apps = this._appsForCategory(cat);
            if (apps.length === 0)
                continue;

            const btn = new St.Button({
                style_class: 'zeravos-startmenu-cat-btn',
                x_expand: true,
                x_align: Clutter.ActorAlign.FILL,
                reactive: true,
                can_focus: true,
            });
            const row = new St.BoxLayout({
                vertical: false,
                style: 'spacing: 14px;',
                x_expand: true,
            });
            row.add_child(new St.Icon({
                icon_name: cat.icon,
                icon_size: 28,
                y_align: Clutter.ActorAlign.CENTER,
            }));
            const lbl = new St.Label({
                text: cat.label,
                y_align: Clutter.ActorAlign.CENTER,
                x_align: Clutter.ActorAlign.START,
                x_expand: true,
                style: 'font-size: 13.5px; font-weight: 500;',
            });
            lbl.clutter_text.set_ellipsize(Pango.EllipsizeMode.END);
            row.add_child(lbl);
            row.add_child(new St.Icon({
                icon_name: 'go-next-symbolic',
                icon_size: 14,
                y_align: Clutter.ActorAlign.CENTER,
                style: 'opacity: 0.55;',
            }));
            btn.set_child(row);
            btn.connect('clicked', () => this._showAppList(cat.label, apps, 'category'));
            this._listBox.add_child(btn);
        }
    }

    _showAppList(title, apps, viewTag) {
        if (!this._listBox)
            return;
        this._currentView = viewTag;
        this._listBox.destroy_all_children();

        if (viewTag !== 'search') {
            const backBtn = new St.Button({
                style_class: 'zeravos-startmenu-back-btn',
                x_expand: true,
                x_align: Clutter.ActorAlign.FILL,
                reactive: true,
                can_focus: true,
            });
            const backRow = new St.BoxLayout({
                vertical: false,
                style: 'spacing: 10px;',
                x_expand: true,
                x_align: Clutter.ActorAlign.START,
            });
            backRow.add_child(new St.Icon({
                icon_name: 'go-previous-symbolic',
                icon_size: 15,
                y_align: Clutter.ActorAlign.CENTER,
            }));
            backRow.add_child(new St.Label({
                text: title,
                y_align: Clutter.ActorAlign.CENTER,
                style: 'font-size: 13.5px; font-weight: 600;',
            }));
            backBtn.set_child(backRow);
            backBtn.connect('clicked', () => this._showCategories());
            this._listBox.add_child(backBtn);
        }

        if (apps.length === 0) {
            this._listBox.add_child(new St.Label({
                text: 'Nenhum aplicativo encontrado',
                style: 'padding: 18px 12px; opacity: 0.6;',
            }));
            return;
        }

        for (const app of apps) {
            const btn = new St.Button({
                style_class: 'zeravos-startmenu-cat-btn',
                x_expand: true,
                x_align: Clutter.ActorAlign.FILL,
                reactive: true,
                can_focus: true,
            });
            const row = new St.BoxLayout({
                vertical: false,
                style: 'spacing: 12px;',
                x_expand: true,
            });
            const ico = new St.Icon({
                gicon: app.icon || new Gio.ThemedIcon({name: 'application-x-executable'}),
                icon_size: 26,
                y_align: Clutter.ActorAlign.CENTER,
            });
            row.add_child(ico);
            const lbl = new St.Label({
                text: app.name,
                y_align: Clutter.ActorAlign.CENTER,
                x_align: Clutter.ActorAlign.START,
                x_expand: true,
                style: 'font-size: 13.5px;',
            });
            lbl.clutter_text.set_ellipsize(Pango.EllipsizeMode.END);
            row.add_child(lbl);
            btn.set_child(row);
            btn.connect('clicked', () => this._launchApp(app.info));
            this._listBox.add_child(btn);
        }
    }

    _launchApp(appInfo) {
        this.close();
        try {
            appInfo.launch([], null);
        } catch (_e) {}
    }

    close() {
        if (!this._isOpen)
            return;
        this._isOpen = false;
        if (this._keyPressId) {
            try { global.stage.disconnect(this._keyPressId); } catch (_e) {}
            this._keyPressId = 0;
        }
        if (this._box) {
            try { this._ext?._liquidGlass?.detach(this._box); } catch (_e) {}
            try { Main.layoutManager.removeChrome(this._box); } catch (_e) {}
            try { this._box.destroy(); } catch (_e) {}
            this._box = null;
        }
        if (this._backdrop) {
            try { Main.layoutManager.removeChrome(this._backdrop); } catch (_e) {}
            try { this._backdrop.destroy(); } catch (_e) {}
            this._backdrop = null;
        }
        this._listBox = null;
        this._searchEntry = null;
        this._allAppsBtn = null;
    }
}
