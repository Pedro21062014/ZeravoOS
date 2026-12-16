// ZeravoOS Desktop Extension:
// 1. Starts on the desktop with the Dock visible instead of the Activities overview.
// 2. Ensures only ONE dock (dash2dock-lite OR ubuntu-dock) is active at a time.
// 3. Keeps Dock / bottom bar, GTK, Icons, and Shell theme synced with system color-scheme.
// 4. Syncs meta_window icon_geometry to Dash2Dock icons so Magic Lamp always animates to the right spot.
// 5. Shows Windows-style clickable window thumbnail previews on Dock icon hover.
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import GObject from 'gi://GObject';
import Meta from 'gi://Meta';
import Mtk from 'gi://Mtk';
import Pango from 'gi://Pango';
import Shell from 'gi://Shell';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as QuickSettings from 'resource:///org/gnome/shell/ui/quickSettings.js';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import {LiquidGlassManager} from './liquidGlass.js';
import {MacMenuBar} from './macMenuBar.js';
import {ZorinStartMenu} from './startMenu.js';

const D2D_UUID = 'dash2dock-lite@icedman.github.com';
const UBD_UUID = 'ubuntu-dock@ubuntu.com';
const STATE_ACTIVE = 1;

export default class ZeravoDesktopExtension extends Extension {
    enable() {
        this._syncingTheme = false;
        this._switchingDock = false;
        this._signals = [];
        this._winSignals = [];
        this._hoverTimer = 0;
        this._hideTimer = 0;
        this._geomTimer = 0;
        this._hoveredItem = null;
        this._dockHoverPill = null;
        this._dockHoverTarget = null;
        this._previewBox = null;
        this._previewAppId = null;
        this._snapBox = null;
        this._snapPreview = null;
        this._snapActions = [];
        this._snapHoverWin = null;
        this._snapHoverTicks = 0;
        this._snapHideTicks = 0;
        this._snapPollTimer = 0;
        this._wmPrefs = this._trySettings('org.gnome.desktop.wm.preferences');
        this._ownSettings = this._loadOwnSettings();
        this._liquidGlass = new LiquidGlassManager(this);
        this._macMenuBar = new MacMenuBar();
        this._startMenu = new ZorinStartMenu(this);
        this._liquidGlassId = 0;
        this._macMenuBarId = 0;
        this._appMenuStyleId = 0;

        if (Main.layoutManager._startingUp) {
            this._realHasOverview = Main.sessionMode.hasOverview;
            Main.sessionMode.hasOverview = false;
            this._startupId = Main.layoutManager.connect('startup-complete', () => {
                Main.sessionMode.hasOverview = this._realHasOverview;
                Main.layoutManager.disconnect(this._startupId);
                this._startupId = 0;
                this._updateAllIconGeometries();
            });
        }

        // Never allow ubuntu-dock to run alongside or replace dash2dock-lite (prevents dual docks & stacked bars)
        this._extStateId = Main.extensionManager.connect('extension-state-changed', (_mgr, ext) => {
            if (this._switchingDock || !ext || ext.state !== STATE_ACTIVE)
                return;
            if (ext.uuid === UBD_UUID) {
                this._disableOtherDock(UBD_UUID);
            } else if (ext.uuid === D2D_UUID) {
                this._disableOtherDock(UBD_UUID);
                GLib.timeout_add(GLib.PRIORITY_DEFAULT, 600, () => {
                    this._updateAllIconGeometries();
                    this._syncLiquidGlass();
                    return GLib.SOURCE_REMOVE;
                });
            }
        });

        const ubdExt = Main.extensionManager.lookup(UBD_UUID);
        if (ubdExt?.state === STATE_ACTIVE) {
            this._disableOtherDock(UBD_UUID);
        }

        // Sync Dock, GTK, Icon, and Shell themes whenever system color-scheme changes
        this._ifaceSettings = new Gio.Settings({schema_id: 'org.gnome.desktop.interface'});
        this._colorSchemeId = this._ifaceSettings.connect('changed::color-scheme', () => {
            this._syncSystemTheme();
        });
        this._liquidGlassTransparencyId = 0;
        if (this._ownSettings) {
            this._liquidGlassId = this._ownSettings.connect('changed::liquid-glass', () => {
                this._syncLiquidGlass();
                this._syncSystemTheme();
            });
            this._liquidGlassTransparencyId = this._ownSettings.connect('changed::liquid-glass-transparency', () => {
                this._syncLiquidGlass();
            });
            this._macMenuBarId = this._ownSettings.connect('changed::macos-menubar', () => {
                this._syncMacMenuBar();
            });
            this._appMenuStyleId = this._ownSettings.connect('changed::app-menu-style', () => {
                this._syncStartMenu();
            });
        }
        this._syncSystemTheme();
        this._syncLiquidGlass();
        this._syncMacMenuBar();
        this._syncStartMenu();

        // Keep window icon geometry updated for Magic Lamp minimize/unminimize
        this._d2dSettings = this._trySettings('org.gnome.shell.extensions.dash2dock-lite');
        if (this._d2dSettings) {
            this._signals.push([
                this._d2dSettings,
                this._d2dSettings.connect('changed', () => {
                    this._scheduleGeometryUpdate();
                }),
            ]);
        }

        this._signals.push([
            global.display,
            global.display.connect('window-created', (_d, win) => {
                this._trackWindow(win);
                this._scheduleGeometryUpdate();
            }),
        ]);
        this._signals.push([
            global.display,
            global.display.connect('notify::focus-window', () => {
                this._updateAllIconGeometries();
            }),
        ]);
        this._signals.push([
            global.window_manager,
            global.window_manager.connect('minimize', (_wm, actor) => {
                if (actor?.meta_window)
                    this._updateWindowGeometry(actor.meta_window);
                this._hidePreviewImmediate();
            }),
        ]);
        this._signals.push([
            global.window_manager,
            global.window_manager.connect('map', () => {
                this._scheduleGeometryUpdate();
            }),
        ]);

        // Track existing windows
        for (const actor of global.get_window_actors()) {
            if (actor?.meta_window)
                this._trackWindow(actor.meta_window);
        }
        this._scheduleGeometryUpdate();

        this._periodicGeomTimer = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 1000, () => {
            if (!Main.overview.visible)
                this._updateAllIconGeometries();
            return GLib.SOURCE_CONTINUE;
        });

        // Hover preview on Dash2Dock icons
        this._previewActions = [];
        this._signals.push([
            global.stage,
            global.stage.connect('captured-event', (_stage, event) => {
                if (event.type() === Clutter.EventType.MOTION) {
                    const [x, y] = event.get_coords();
                    this._onPointerMove(x, y);
                } else if (event.type() === Clutter.EventType.BUTTON_PRESS) {
                    const [x, y] = event.get_coords();
                    if (this._snapBox && this._snapBox.visible) {
                        for (const act of (this._snapActions || [])) {
                            if (this._isPointInActor(x, y, act.actor)) {
                                act.fn();
                                return Clutter.EVENT_STOP;
                            }
                        }
                        if (!this._isPointInActor(x, y, this._snapBox))
                            this._hideSnapLayouts();
                    }
                    if (this._previewBox && this._previewBox.visible) {
                        for (const act of (this._previewActions || [])) {
                            if (this._isPointInActor(x, y, act.actor)) {
                                act.fn();
                                return Clutter.EVENT_STOP;
                            }
                        }
                        if (!this._isPointInActor(x, y, this._previewBox))
                            this._hidePreviewImmediate();
                    }
                }
                return Clutter.EVENT_PROPAGATE;
            }),
        ]);

        // Never allow previews, Aero Peek clones, or Snap Layouts to appear over Overview / App Menu
        this._signals.push([
            Main.overview,
            Main.overview.connect('showing', () => {
                if (this._hoverTimer) {
                    GLib.source_remove(this._hoverTimer);
                    this._hoverTimer = 0;
                }
                if (this._hideTimer) {
                    GLib.source_remove(this._hideTimer);
                    this._hideTimer = 0;
                }
                this._hoveredItem = null;
                this._hidePreviewImmediate();
                this._hideSnapLayouts();
            }),
        ]);
        this._signals.push([
            Main.overview,
            Main.overview.connect('shown', () => {
                this._hidePreviewImmediate();
                this._hideSnapLayouts();
            }),
        ]);

        // Poll pointer over Maximize button for Windows 11-style Snap Layouts popup
        this._snapPollTimer = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 120, () => {
            this._pollMaximizeHover();
            return GLib.SOURCE_CONTINUE;
        });

        GLib.idle_add(GLib.PRIORITY_DEFAULT_IDLE, () => {
            this._initQuickSettings();
            return GLib.SOURCE_REMOVE;
        });
    }

    _trackWindow(win) {
        if (!win)
            return;
        const posId = win.connect('position-changed', () => {
            this._updateWindowGeometry(win);
        });
        const sizeId = win.connect('size-changed', () => {
            this._updateWindowGeometry(win);
        });
        const unm = win.connect('unmanaged', () => {
            this._winSignals = this._winSignals.filter(entry => {
                if (entry[0] === win) {
                    try { win.disconnect(entry[1]); } catch (_e) {}
                    return false;
                }
                return true;
            });
        });
        this._winSignals.push([win, posId], [win, sizeId], [win, unm]);
    }

    _scheduleGeometryUpdate() {
        if (this._geomTimer) {
            GLib.source_remove(this._geomTimer);
            this._geomTimer = 0;
        }
        this._geomTimer = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 250, () => {
            this._geomTimer = 0;
            this._updateAllIconGeometries();
            return GLib.SOURCE_REMOVE;
        });
    }

    _getD2DDockItems() {
        try {
            const ext = Main.extensionManager.lookup(D2D_UUID);
            const docks = ext?.stateObj?.docks;
            if (!docks || !docks.length)
                return [];
            const items = [];
            for (const dock of docks) {
                const icons = dock?._icons || [];
                for (const c of icons) {
                    const app = c?._appwell?.app || c?._app || c?.app;
                    if (app)
                        items.push({item: c, app, dock});
                }
            }
            return items;
        } catch (_e) {
            return [];
        }
    }

    _getFallbackDockRect(monitorIndex) {
        const monitor = Main.layoutManager.monitors[monitorIndex] || Main.layoutManager.primaryMonitor;
        if (!monitor)
            return new Mtk.Rectangle({x: 600, y: 760, width: 48, height: 48});
        let loc = 0;
        try {
            if (this._d2dSettings)
                loc = this._d2dSettings.get_int('dock-location');
        } catch (_e) {}
        if (loc === 1) {
            // Left
            return new Mtk.Rectangle({
                x: monitor.x + 8,
                y: monitor.y + Math.floor(monitor.height / 2) - 24,
                width: 48,
                height: 48,
            });
        }
        if (loc === 2) {
            // Right
            return new Mtk.Rectangle({
                x: monitor.x + monitor.width - 56,
                y: monitor.y + Math.floor(monitor.height / 2) - 24,
                width: 48,
                height: 48,
            });
        }
        if (loc === 3) {
            // Top
            return new Mtk.Rectangle({
                x: monitor.x + Math.floor(monitor.width / 2) - 24,
                y: monitor.y + 8,
                width: 48,
                height: 48,
            });
        }
        // Bottom (default for macOS & Windows 11)
        return new Mtk.Rectangle({
            x: monitor.x + Math.floor(monitor.width / 2) - 24,
            y: monitor.y + monitor.height - 56,
            width: 48,
            height: 48,
        });
    }

    _updateWindowGeometry(win) {
        if (!win || win.skip_taskbar)
            return;
        try {
            const d2dExt = Main.extensionManager.lookup(D2D_UUID);
            if (!d2dExt || d2dExt.state !== STATE_ACTIVE)
                return;

            const items = this._getD2DDockItems().filter(e => e.item && e.item.visible !== false);
            const winMon = win.get_monitor();
            const monitor = Main.layoutManager.monitors[winMon] || Main.layoutManager.primaryMonitor;
            const tracker = Shell.WindowTracker.get_default();
            const winApp = tracker ? tracker.get_window_app(win) : null;
            const winAppId = winApp && winApp.get_id ? winApp.get_id() : null;
            const winPid = win.get_pid();

            const pickBest = candidates => {
                if (!candidates.length)
                    return null;
                return candidates.find(e => e.dock?.monitorIndex === winMon) || candidates[0];
            };

            let match = null;
            if (winApp) {
                match = pickBest(items.filter(e =>
                    e.app === winApp || (winAppId && e.app.get_id && e.app.get_id() === winAppId)
                ));
            }
            if (!match) {
                match = pickBest(items.filter(e => {
                    const appWins = e.app.get_windows ? e.app.get_windows() : [];
                    return appWins.includes(win);
                }));
            }
            if (!match && winPid) {
                match = pickBest(items.filter(e => {
                    const pids = e.app.get_pids ? e.app.get_pids() : [];
                    return pids.includes(winPid);
                }));
            }

            let loc = 0;
            try {
                if (this._d2dSettings)
                    loc = this._d2dSettings.get_int('dock-location');
            } catch (_e) {}

            let rect = null;
            if (match && monitor) {
                const targetActor = match.item._icon || match.item;
                const [px, py] = targetActor.get_transformed_position();
                const [pw, ph] = targetActor.get_transformed_size();
                if (pw > 0 && ph > 0 && (px !== 0 || py !== 0)) {
                    let rx = Math.round(px);
                    let ry = Math.round(py);
                    let rw = Math.round(pw);
                    let rh = Math.round(ph);

                    // Snap outer edge to dock-location so Magic Lamp's EPSILON=40 check
                    // always resolves the exact side (prevents going to TOP/LEFT/RIGHT by mistake)
                    if (loc === 0) {
                        rh = Math.max(rh, 48);
                        ry = Math.max(ry, monitor.y + monitor.height - rh);
                    } else if (loc === 1) {
                        rw = Math.max(rw, 48);
                        rx = monitor.x;
                    } else if (loc === 2) {
                        rw = Math.max(rw, 48);
                        rx = monitor.x + monitor.width - rw;
                    } else if (loc === 3) {
                        rh = Math.max(rh, 48);
                        ry = monitor.y;
                    }

                    rect = new Mtk.Rectangle({x: rx, y: ry, width: rw, height: rh});
                }
            }

            if (!rect)
                rect = this._getFallbackDockRect(winMon);

            if (!this._lastIconGeom)
                this._lastIconGeom = new WeakMap();
            const prev = this._lastIconGeom.get(win);
            if (!prev || prev.x !== rect.x || prev.y !== rect.y || prev.width !== rect.width || prev.height !== rect.height) {
                this._lastIconGeom.set(win, {x: rect.x, y: rect.y, width: rect.width, height: rect.height});
                win.set_icon_geometry(rect);
            }
        } catch (_e) {
        }
    }

    _updateAllIconGeometries() {
        for (const actor of global.get_window_actors()) {
            if (actor?.meta_window)
                this._updateWindowGeometry(actor.meta_window);
        }
    }

    _isPointInActor(px, py, actor) {
        if (!actor || !actor.visible)
            return false;
        try {
            const [ax, ay] = actor.get_transformed_position();
            const [aw, ah] = actor.get_transformed_size();
            return px >= ax && px <= ax + aw && py >= ay && py <= ay + ah;
        } catch (_e) {
            return false;
        }
    }

    _isPanelLayout() {
        try {
            return !!this._d2dSettings?.get_boolean('panel-mode');
        } catch (_e) {
            return false;
        }
    }

    _updateDockHoverPill(px, py) {
        if (!this._isPanelLayout() || Main.overview.visible || Main.overview._shown) {
            this._hideDockHoverPill();
            return;
        }
        try {
            const ext = Main.extensionManager.lookup(D2D_UUID);
            const docks = ext?.stateObj?.docks;
            if (!docks || !docks.length) {
                this._hideDockHoverPill();
                return;
            }
            let hitDock = null;
            let hitActor = null;
            for (const dock of docks) {
                const candidates = [...(dock?._icons || [])];
                if (dock?.dash?._showAppsIcon && !candidates.includes(dock.dash._showAppsIcon))
                    candidates.push(dock.dash._showAppsIcon);
                for (const c of candidates) {
                    const target = c?._icon || c;
                    if (target && this._isPointInActor(px, py, target)) {
                        hitDock = dock;
                        hitActor = target;
                        break;
                    }
                }
                if (hitActor)
                    break;
            }
            if (!hitDock || !hitActor) {
                this._hideDockHoverPill();
                return;
            }

            const isDark = (this._ifaceSettings?.get_string('color-scheme') || 'prefer-dark').includes('dark');
            const pillStyle = isDark
                ? 'background-color: rgba(255, 255, 255, 0.14); border: 1px solid rgba(255, 255, 255, 0.18); border-radius: 10px;'
                : 'background-color: rgba(0, 0, 0, 0.09); border: 1px solid rgba(0, 0, 0, 0.12); border-radius: 10px;';

            if (!this._dockHoverPill) {
                this._dockHoverPill = new St.Widget({
                    name: 'zeravos-dock-hover-pill',
                    reactive: false,
                    style: pillStyle,
                });
            } else {
                this._dockHoverPill.style = pillStyle;
            }

            const curParent = this._dockHoverPill.get_parent();
            if (curParent !== hitDock) {
                if (curParent)
                    curParent.remove_child(this._dockHoverPill);
                hitDock.add_child(this._dockHoverPill);
                if (hitDock.dash && hitDock.dash.get_parent() === hitDock)
                    hitDock.set_child_below_sibling(this._dockHoverPill, hitDock.dash);
            }

            const [dx, dy] = hitDock.get_transformed_position();
            const [ix, iy] = hitActor.get_transformed_position();
            const [iw, ih] = hitActor.get_transformed_size();
            if (!Number.isFinite(dx) || !Number.isFinite(ix) || iw < 4 || ih < 4) {
                this._hideDockHoverPill();
                return;
            }
            const pad = 6;
            this._dockHoverPill.set_position(Math.round(ix - dx - pad), Math.round(iy - dy - pad));
            this._dockHoverPill.set_size(Math.round(iw + pad * 2), Math.round(ih + pad * 2));
            this._dockHoverPill.show();
            this._dockHoverTarget = hitActor;
        } catch (_e) {
            this._hideDockHoverPill();
        }
    }

    _hideDockHoverPill() {
        this._dockHoverTarget = null;
        if (this._dockHoverPill) {
            try { this._dockHoverPill.hide(); } catch (_e) {}
        }
    }

    _destroyDockHoverPill() {
        this._dockHoverTarget = null;
        if (this._dockHoverPill) {
            try {
                const p = this._dockHoverPill.get_parent();
                if (p) p.remove_child(this._dockHoverPill);
                this._dockHoverPill.destroy();
            } catch (_e) {}
            this._dockHoverPill = null;
        }
    }

    _onPointerMove(px, py) {
        if (Main.overview.visible || Main.overview._shown) {
            if (this._hoverTimer) {
                GLib.source_remove(this._hoverTimer);
                this._hoverTimer = 0;
            }
            this._hoveredItem = null;
            this._hideDockHoverPill();
            this._hidePreviewImmediate();
            return;
        }
        this._updateDockHoverPill(px, py);

        // Keep popup alive while pointer is inside it
        if (this._previewBox && this._previewBox.visible && this._isPointInActor(px, py, this._previewBox)) {
            if (this._hideTimer) {
                GLib.source_remove(this._hideTimer);
                this._hideTimer = 0;
            }
            return;
        }

        const items = this._getD2DDockItems();
        let hit = null;
        for (const entry of items) {
            const targetActor = entry.item._icon || entry.item;
            if (this._isPointInActor(px, py, targetActor)) {
                hit = entry;
                break;
            }
        }

        if (hit) {
            if (this._hideTimer) {
                GLib.source_remove(this._hideTimer);
                this._hideTimer = 0;
            }
            const appId = hit.app.get_id ? hit.app.get_id() : hit.app.get_name();
            if (this._hoveredItem !== hit.item) {
                this._hoveredItem = hit.item;
                if (this._hoverTimer) {
                    GLib.source_remove(this._hoverTimer);
                    this._hoverTimer = 0;
                }
                this._hoverTimer = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 420, () => {
                    this._hoverTimer = 0;
                    this._showWindowPreview(hit);
                    return GLib.SOURCE_REMOVE;
                });
            } else if (this._previewBox && this._previewBox.visible && this._previewAppId !== appId) {
                this._showWindowPreview(hit);
            }
        } else {
            this._hoveredItem = null;
            if (this._hoverTimer) {
                GLib.source_remove(this._hoverTimer);
                this._hoverTimer = 0;
            }
            if (this._previewBox && this._previewBox.visible && !this._hideTimer) {
                this._hideTimer = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 220, () => {
                    this._hideTimer = 0;
                    this._hidePreviewImmediate();
                    return GLib.SOURCE_REMOVE;
                });
            }
        }
    }

    _showWindowPreview(hit) {
        try {
            const app = hit.app;
            const wins = (app.get_windows ? app.get_windows() : []).filter(w => !w.skip_taskbar);
            if (!wins.length) {
                this._hidePreviewImmediate();
                return;
            }

            this._hidePreviewImmediate();
            this._previewAppId = app.get_id ? app.get_id() : app.get_name();

            const isDark = (this._ifaceSettings?.get_string('color-scheme') || 'prefer-dark').includes('dark');
            const bgStyle = isDark
                ? 'background-color: rgba(24, 26, 33, 0.92); border: 1px solid rgba(255,255,255,0.14); color: #f3f4f6;'
                : 'background-color: rgba(248, 249, 252, 0.94); border: 1px solid rgba(0,0,0,0.12); color: #111827;';
            const cardBg = isDark
                ? 'background-color: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.08);'
                : 'background-color: rgba(0,0,0,0.04); border: 1px solid rgba(0,0,0,0.08);';

            this._previewBox = new St.BoxLayout({
                vertical: false,
                reactive: true,
                style: `${bgStyle} border-radius: 14px; padding: 10px; spacing: 10px; box-shadow: 0 12px 32px rgba(0,0,0,0.45);`,
            });

            const shownWins = wins.slice(0, 4);
            for (const win of shownWins) {
                const actor = win.get_compositor_private();
                const card = new St.BoxLayout({
                    vertical: true,
                    reactive: true,
                    style: `${cardBg} border-radius: 10px; padding: 8px; spacing: 6px;`,
                });

                // Header row: title + close button (NOT nested inside another St.Button)
                const headerRow = new St.BoxLayout({
                    vertical: false,
                    style: 'spacing: 6px; width: 196px;',
                });
                const titleLbl = new St.Label({
                    text: win.get_title() || app.get_name() || 'Janela',
                    x_expand: true,
                    y_align: Clutter.ActorAlign.CENTER,
                    style: 'font-size: 11px; font-weight: 600;',
                });
                titleLbl.clutter_text.set_ellipsize(Pango.EllipsizeMode.END);
                headerRow.add_child(titleLbl);

                const closeBtn = new St.Button({
                    label: '×',
                    reactive: true,
                    can_focus: true,
                    style: 'font-size: 14px; font-weight: bold; padding: 1px 8px; border-radius: 6px; background-color: rgba(239, 68, 68, 0.25); color: #f87171;',
                });
                const doClose = () => {
                    this._hidePreviewImmediate();
                    try {
                        const ts = global.display.get_current_time_roundtrip
                            ? global.display.get_current_time_roundtrip()
                            : global.get_current_time();
                        win.delete(ts || global.get_current_time());
                    } catch (_e) {}
                };
                closeBtn.connect('clicked', doClose);
                this._previewActions.push({actor: closeBtn, fn: doClose});
                headerRow.add_child(closeBtn);
                card.add_child(headerRow);

                // Live thumbnail clone wrapped in its own clickable button
                const thumbW = 196;
                const thumbH = 116;
                const thumbWrap = new St.Widget({
                    width: thumbW,
                    height: thumbH,
                    clip_to_allocation: true,
                    style: 'border-radius: 7px; background-color: rgba(0,0,0,0.22);',
                });

                if (actor && actor.width > 0 && actor.height > 0) {
                    const scale = Math.min(thumbW / actor.width, thumbH / actor.height);
                    const clone = new Clutter.Clone({
                        source: actor,
                        width: Math.round(actor.width * scale),
                        height: Math.round(actor.height * scale),
                    });
                    clone.set_position(
                        Math.round((thumbW - clone.width) / 2),
                        Math.round((thumbH - clone.height) / 2)
                    );
                    thumbWrap.add_child(clone);
                }

                const thumbBtn = new St.Button({
                    reactive: true,
                    can_focus: true,
                    child: thumbWrap,
                });
                const doActivate = () => {
                    this._hidePreviewImmediate();
                    Main.activateWindow(win);
                };
                thumbBtn.connect('clicked', doActivate);
                this._previewActions.push({actor: thumbBtn, fn: doActivate});

                card.add_child(thumbBtn);
                this._previewBox.add_child(card);
            }

            Main.layoutManager.addChrome(this._previewBox, {
                affectsInputRegion: true,
                affectsStruts: false,
                trackFullscreen: false,
            });

            // Position relative to the hovered dock icon
            const targetActor = hit.item._icon || hit.item;
            const [ix, iy] = targetActor.get_transformed_position();
            const [iw, ih] = targetActor.get_transformed_size();
            const [, natW] = this._previewBox.get_preferred_width(-1);
            const [, natH] = this._previewBox.get_preferred_height(-1);

            const monitor = Main.layoutManager.primaryMonitor || Main.layoutManager.monitors[0];
            let loc = 0;
            try {
                if (this._d2dSettings)
                    loc = this._d2dSettings.get_int('dock-location');
            } catch (_e) {}

            let px, py;
            if (loc === 1) {
                // Left dock -> place to the right of icon
                px = ix + iw + 14;
                py = iy + ih / 2 - natH / 2;
            } else {
                // Bottom dock -> place above icon
                px = ix + iw / 2 - natW / 2;
                py = iy - natH - 16;
            }

            if (monitor) {
                px = Math.max(monitor.x + 12, Math.min(px, monitor.x + monitor.width - natW - 12));
                py = Math.max(monitor.y + 36, Math.min(py, monitor.y + monitor.height - natH - 12));
            }
            this._previewBox.set_position(Math.round(px), Math.round(py));
            if (this._liquidGlass?.enabled) {
                this._liquidGlass.attach(this._previewBox, {
                    radius: 14,
                    bezel: 16,
                    refract: 0.90,
                    transparentHost: true,
                });
            }
            if (Main.layoutManager._queueUpdateRegions)
                Main.layoutManager._queueUpdateRegions();
        } catch (_e) {
            this._hidePreviewImmediate();
        }
    }

    _hidePreviewImmediate() {
        this._previewActions = [];
        if (this._previewBox) {
            try {
                this._liquidGlass?.detach(this._previewBox);
                Main.layoutManager.removeChrome(this._previewBox);
                this._previewBox.destroy();
            } catch (_e) {}
            this._previewBox = null;
        }
        this._previewAppId = null;
    }

    _pollMaximizeHover() {
        try {
            if (Main.overview.visible) {
                this._hideSnapLayouts();
                this._hidePreviewImmediate();
                return;
            }
            const [px, py, mods] = global.get_pointer();

            if (this._dockHoverTarget && !this._isPointInActor(px, py, this._dockHoverTarget)) {
                this._hideDockHoverPill();
            }

            // Cancel pending hover preview or hide visible preview if pointer left both dock icon and preview box
            if (this._hoverTimer && this._hoveredItem) {
                const targetActor = this._hoveredItem._icon || this._hoveredItem;
                if (!this._isPointInActor(px, py, targetActor)) {
                    GLib.source_remove(this._hoverTimer);
                    this._hoverTimer = 0;
                    this._hoveredItem = null;
                }
            }
            if (this._previewBox && this._previewBox.visible) {
                const inBox = this._isPointInActor(px, py, this._previewBox);
                const inIcon = this._hoveredItem
                    ? this._isPointInActor(px, py, this._hoveredItem._icon || this._hoveredItem)
                    : false;
                if (inBox || inIcon) {
                    this._previewOutTicks = 0;
                } else {
                    this._previewOutTicks = (this._previewOutTicks || 0) + 1;
                    if (this._previewOutTicks >= 2) {
                        this._previewOutTicks = 0;
                        this._hoveredItem = null;
                        this._hidePreviewImmediate();
                    }
                }
            }

            // Do not trigger Snap Layouts while dragging/pressing a mouse button
            if (mods & (Clutter.ModifierType.BUTTON1_MASK | Clutter.ModifierType.BUTTON3_MASK)) {
                this._snapHoverTicks = 0;
                return;
            }

            // Keep Snap Layouts popup open while pointer is inside it
            if (this._snapBox && this._snapBox.visible && this._isPointInActor(px, py, this._snapBox)) {
                this._snapHideTicks = 0;
                return;
            }

            // Find topmost normal window under (px, py)
            const ws = global.workspace_manager.get_active_workspace();
            const wins = global.display.sort_windows_by_stacking(ws.list_windows()).reverse();
            let hitWin = null;
            let btnLayout = ':minimize,maximize,close';
            try {
                if (this._wmPrefs)
                    btnLayout = this._wmPrefs.get_string('button-layout') || btnLayout;
            } catch (_e) {}
            const isLeftButtons = btnLayout.indexOf('maximize') !== -1 &&
                (btnLayout.indexOf(':') === -1 || btnLayout.indexOf('maximize') < btnLayout.indexOf(':'));

            for (const w of wins) {
                if (!w || w.minimized || w.skip_taskbar || w.get_window_type() !== Meta.WindowType.NORMAL)
                    continue;
                const r = w.get_frame_rect();
                if (px >= r.x && px <= r.x + r.width && py >= r.y && py <= r.y + r.height) {
                    // Topmost window at pointer: check if pointer is over Maximize button in titlebar
                    if (py >= r.y && py <= r.y + 44) {
                        const inMaxBtn = isLeftButtons
                            ? (px >= r.x + 44 && px <= r.x + 92)
                            : (px >= r.x + r.width - 96 && px <= r.x + r.width - 38);
                        if (inMaxBtn && w.can_maximize && w.can_maximize())
                            hitWin = w;
                    }
                    break;
                }
            }

            if (hitWin) {
                this._snapHideTicks = 0;
                if (this._snapHoverWin === hitWin) {
                    this._snapHoverTicks += 1;
                    if (this._snapHoverTicks === 4 && (!this._snapBox || !this._snapBox.visible)) {
                        const r = hitWin.get_frame_rect();
                        this._showSnapLayouts(hitWin, px, r.y + 40);
                    }
                } else {
                    this._snapHoverWin = hitWin;
                    this._snapHoverTicks = 1;
                }
            } else {
                this._snapHoverWin = null;
                this._snapHoverTicks = 0;
                if (this._snapBox && this._snapBox.visible) {
                    this._snapHideTicks += 1;
                    if (this._snapHideTicks >= 3)
                        this._hideSnapLayouts();
                } else if (this._snapPreview) {
                    this._hideSnapPreview();
                }
            }
        } catch (_e) {
        }
    }

    _showSnapLayouts(win, anchorX, anchorY) {
        this._hideSnapLayouts();
        this._snapClosing = false;
        try {
            const isDark = (this._ifaceSettings?.get_string('color-scheme') || 'prefer-dark').includes('dark');
            const bgStyle = isDark
                ? 'background-color: rgba(24, 26, 34, 0.95); border: 1px solid rgba(255,255,255,0.16); color: #f3f4f6;'
                : 'background-color: rgba(248, 249, 252, 0.96); border: 1px solid rgba(0,0,0,0.14); color: #111827;';
            const zoneIdle = isDark
                ? 'background-color: rgba(255,255,255,0.13); border: 1px solid rgba(255,255,255,0.22); border-radius: 5px;'
                : 'background-color: rgba(0,0,0,0.08); border: 1px solid rgba(0,0,0,0.16); border-radius: 5px;';
            const zoneHover = 'background-color: rgba(10, 132, 255, 0.82); border: 1px solid #60a5fa; border-radius: 5px;';

            this._snapBox = new St.BoxLayout({
                vertical: true,
                reactive: true,
                style: `${bgStyle} border-radius: 14px; padding: 12px; spacing: 8px; box-shadow: 0 12px 32px rgba(0,0,0,0.45);`,
            });

            const headerLbl = new St.Label({
                text: 'Dividir Tela',
                style: 'font-size: 11px; font-weight: 700; opacity: 0.78;',
            });
            this._snapBox.add_child(headerLbl);

            // 4 Windows 11-style Snap Layout templates (zones in fractional [fx, fy, fw, fh])
            const templates = [
                // 50 / 50
                [[0, 0, 0.5, 1], [0.5, 0, 0.5, 1]],
                // 66 / 34
                [[0, 0, 0.66, 1], [0.66, 0, 0.34, 1]],
                // 50 left + 2x25 right
                [[0, 0, 0.5, 1], [0.5, 0, 0.5, 0.5], [0.5, 0.5, 0.5, 0.5]],
                // 4 quadrants (2x2)
                [[0, 0, 0.5, 0.5], [0.5, 0, 0.5, 0.5], [0, 0.5, 0.5, 0.5], [0.5, 0.5, 0.5, 0.5]],
            ];

            const tplW = 92;
            const tplH = 56;
            const gap = 3;

            for (let rowIdx = 0; rowIdx < 2; rowIdx++) {
                const rowBox = new St.BoxLayout({vertical: false, style: 'spacing: 10px;'});
                for (let colIdx = 0; colIdx < 2; colIdx++) {
                    const zones = templates[rowIdx * 2 + colIdx];
                    const tpl = new St.Widget({width: tplW, height: tplH, reactive: true});
                    for (const [fx, fy, fw, fh] of zones) {
                        const zx = Math.round(fx * tplW) + gap;
                        const zy = Math.round(fy * tplH) + gap;
                        const zw = Math.max(10, Math.round(fw * tplW) - gap * 2);
                        const zh = Math.max(10, Math.round(fh * tplH) - gap * 2);
                        const zBtn = new St.Button({
                            reactive: true,
                            can_focus: true,
                            x: zx,
                            y: zy,
                            width: zw,
                            height: zh,
                            style: zoneIdle,
                        });
                        zBtn.connect('enter-event', () => {
                            if (this._snapClosing || !this._snapBox || !this._snapBox.visible)
                                return;
                            zBtn.style = zoneHover;
                            this._showSnapPreview(win, fx, fy, fw, fh);
                        });
                        zBtn.connect('leave-event', () => {
                            zBtn.style = zoneIdle;
                            this._hideSnapPreview();
                        });
                        const doSnap = () => {
                            this._snapClosing = true;
                            this._hideSnapPreview();
                            this._hideSnapLayouts();
                            this._snapWindowToZone(win, fx, fy, fw, fh);
                            GLib.idle_add(GLib.PRIORITY_DEFAULT_IDLE, () => {
                                this._hideSnapPreview();
                                return GLib.SOURCE_REMOVE;
                            });
                        };
                        zBtn.connect('clicked', doSnap);
                        this._snapActions.push({actor: zBtn, fn: doSnap});
                        tpl.add_child(zBtn);
                    }
                    rowBox.add_child(tpl);
                }
                this._snapBox.add_child(rowBox);
            }

            Main.layoutManager.addChrome(this._snapBox, {
                affectsInputRegion: true,
                affectsStruts: false,
                trackFullscreen: false,
            });

            const [, natW] = this._snapBox.get_preferred_width(-1);
            const [, natH] = this._snapBox.get_preferred_height(-1);
            const monitor = Main.layoutManager.monitors[win.get_monitor()] || Main.layoutManager.primaryMonitor;
            let px = Math.round(anchorX - natW / 2);
            let py = Math.round(anchorY + 6);
            if (monitor) {
                px = Math.max(monitor.x + 12, Math.min(px, monitor.x + monitor.width - natW - 12));
                py = Math.max(monitor.y + 34, Math.min(py, monitor.y + monitor.height - natH - 12));
            }
            this._snapBox.set_position(px, py);
            if (this._liquidGlass?.enabled) {
                this._liquidGlass.attach(this._snapBox, {
                    radius: 14,
                    bezel: 16,
                    refract: 0.90,
                    transparentHost: true,
                });
            }
            if (Main.layoutManager._queueUpdateRegions)
                Main.layoutManager._queueUpdateRegions();
        } catch (_e) {
            this._hideSnapLayouts();
        }
    }

    _showSnapPreview(win, fx, fy, fw, fh) {
        if (this._snapClosing || !this._snapBox || !this._snapBox.visible)
            return;
        try {
            const monIdx = win.get_monitor();
            const wa = Main.layoutManager.getWorkAreaForMonitor(monIdx);
            if (!wa)
                return;
            const pad = 6;
            const tx = Math.round(wa.x + wa.width * fx) + pad;
            const ty = Math.round(wa.y + wa.height * fy) + pad;
            const tw = Math.max(40, Math.round(wa.width * fw) - pad * 2);
            const th = Math.max(40, Math.round(wa.height * fh) - pad * 2);

            if (!this._snapPreview) {
                this._snapPreview = new St.Widget({
                    name: 'zeravos-snap-preview',
                    reactive: false,
                    style: 'background-color: rgba(186, 224, 255, 0.30); border: 2px solid rgba(255, 255, 255, 0.88); border-radius: 14px; box-shadow: 0 8px 28px rgba(0, 0, 0, 0.28);',
                });
                Main.uiGroup.add_child(this._snapPreview);
            }
            this._snapPreview.set_position(tx, ty);
            this._snapPreview.set_size(tw, th);
            this._snapPreview.show();
            if (this._snapBox && this._snapBox.visible) {
                Main.uiGroup.set_child_above_sibling(this._snapBox, this._snapPreview);
            }
        } catch (_e) {
            this._hideSnapPreview();
        }
    }

    _hideSnapPreview() {
        const preview = this._snapPreview;
        this._snapPreview = null;
        if (preview) {
            try { preview.hide(); } catch (_e) {}
            try {
                const parent = preview.get_parent();
                if (parent)
                    parent.remove_child(preview);
            } catch (_e) {}
            try { preview.destroy(); } catch (_e) {}
        }
        // Sweep any orphan preview overlay just in case
        try {
            for (const child of Main.uiGroup.get_children()) {
                if (child && child.name === 'zeravos-snap-preview') {
                    try { child.hide(); } catch (_e) {}
                    try { Main.uiGroup.remove_child(child); } catch (_e) {}
                    try { child.destroy(); } catch (_e) {}
                }
            }
        } catch (_e) {}
    }

    _snapWindowToZone(win, fx, fy, fw, fh) {
        this._hideSnapPreview();
        try {
            const monIdx = win.get_monitor();
            const wa = Main.layoutManager.getWorkAreaForMonitor(monIdx);
            if (!wa)
                return;
            if (win.get_maximized && win.get_maximized())
                win.unmaximize(Meta.MaximizeFlags.BOTH);
            const tx = Math.round(wa.x + wa.width * fx);
            const ty = Math.round(wa.y + wa.height * fy);
            const tw = Math.round(wa.width * fw);
            const th = Math.round(wa.height * fh);
            win.move_resize_frame(true, tx, ty, tw, th);
            Main.activateWindow(win);
            this._scheduleGeometryUpdate();
        } catch (_e) {
        }
        this._hideSnapPreview();
    }

    _hideSnapLayouts() {
        this._snapClosing = true;
        this._hideSnapPreview();
        this._snapActions = [];
        this._snapHideTicks = 0;
        if (this._snapBox) {
            const box = this._snapBox;
            this._snapBox = null;
            try { this._liquidGlass?.detach(box); } catch (_e) {}
            try { box.hide(); } catch (_e) {}
            try { Main.layoutManager.removeChrome(box); } catch (_e) {}
            try { box.destroy(); } catch (_e) {}
        }
    }

    _disableOtherDock(uuid) {
        const target = Main.extensionManager.lookup(uuid);
        if (!target || target.state !== STATE_ACTIVE)
            return;
        this._switchingDock = true;
        GLib.idle_add(GLib.PRIORITY_DEFAULT_IDLE, () => {
            try {
                Main.extensionManager.disableExtension(uuid);
            } catch (_e) {
            } finally {
                this._switchingDock = false;
            }
            return GLib.SOURCE_REMOVE;
        });
    }

    _trySettings(schemaId) {
        try {
            const src = Gio.SettingsSchemaSource.get_default();
            if (src && src.lookup(schemaId, true))
                return new Gio.Settings({schema_id: schemaId});
        } catch (_e) {
        }
        return null;
    }

    _loadOwnSettings() {
        try {
            return this.getSettings('org.gnome.shell.extensions.zeravos-desktop');
        } catch (_e) {
            return this._trySettings('org.gnome.shell.extensions.zeravos-desktop');
        }
    }

    _isLiquidGlassEnabled() {
        try {
            if (this._ownSettings)
                return this._ownSettings.get_boolean('liquid-glass');
        } catch (_e) {}
        return true;
    }

    _getLiquidGlassTransparency() {
        try {
            if (this._ownSettings)
                return this._ownSettings.get_double('liquid-glass-transparency');
        } catch (_e) {}
        return 0.72;
    }

    _syncLiquidGlass() {
        if (!this._liquidGlass)
            return;
        const scheme = this._ifaceSettings?.get_string('color-scheme') || 'prefer-dark';
        const isDark = scheme.includes('dark');
        this._liquidGlass.setTransparency(this._getLiquidGlassTransparency());
        if (this._isLiquidGlassEnabled()) {
            this._liquidGlass.enable(isDark);
            this._liquidGlass.setDarkMode(isDark);
        } else {
            this._liquidGlass.disable();
        }
    }

    _syncMacMenuBar() {
        if (!this._macMenuBar)
            return;
        let show = true;
        try {
            if (this._ownSettings)
                show = this._ownSettings.get_boolean('macos-menubar');
        } catch (_e) {}
        if (show)
            this._macMenuBar.enable();
        else
            this._macMenuBar.disable();
    }

    _syncStartMenu() {
        if (!this._startMenu)
            return;
        let style = 'overview';
        try {
            if (this._ownSettings)
                style = this._ownSettings.get_string('app-menu-style') || 'overview';
        } catch (_e) {}
        if (style === 'zorin-menu')
            this._startMenu.enable();
        else
            this._startMenu.disable();
    }

    _syncSystemTheme() {
        if (this._syncingTheme || !this._ifaceSettings)
            return;
        this._syncingTheme = true;
        try {
            const scheme = this._ifaceSettings.get_string('color-scheme') || 'prefer-dark';
            const isDark = scheme.includes('dark');
            const glassOn = this._isLiquidGlassEnabled();

            const gtkTheme = isDark ? 'WhiteSur-Dark' : 'WhiteSur-Light';
            const iconTheme = isDark ? 'Papirus-Dark' : 'Papirus-Light';

            if (this._ifaceSettings.get_string('gtk-theme') !== gtkTheme)
                this._ifaceSettings.set_string('gtk-theme', gtkTheme);
            if (this._ifaceSettings.get_string('icon-theme') !== iconTheme)
                this._ifaceSettings.set_string('icon-theme', iconTheme);

            const userTheme = this._trySettings('org.gnome.shell.extensions.user-theme');
            if (userTheme && userTheme.get_string('name') !== gtkTheme)
                userTheme.set_string('name', gtkTheme);

            const d2d = this._trySettings('org.gnome.shell.extensions.dash2dock-lite');
            if (d2d) {
                const bg = glassOn
                    ? (isDark ? [0.06, 0.08, 0.12, 0.02] : [0.96, 0.98, 1.00, 0.02])
                    : (isDark ? [0.10, 0.10, 0.13, 0.76] : [0.94, 0.95, 0.97, 0.84]);
                const border = glassOn
                    ? [1.0, 1.0, 1.0, 0.0]
                    : (isDark ? [1.0, 1.0, 1.0, 0.14] : [0.0, 0.0, 0.0, 0.12]);
                const indicator = isDark ? [1.0, 1.0, 1.0, 0.92] : [0.12, 0.12, 0.15, 0.90];
                d2d.set_value('background-color', new GLib.Variant('(dddd)', bg));
                d2d.set_value('border-color', new GLib.Variant('(dddd)', border));
                d2d.set_value('running-indicator-color', new GLib.Variant('(dddd)', indicator));
            }

            const d2dUbuntu = this._trySettings('org.gnome.shell.extensions.dash-to-dock');
            if (d2dUbuntu) {
                d2dUbuntu.set_boolean('custom-background-color', true);
                d2dUbuntu.set_string(
                    'background-color',
                    isDark ? 'rgba(24, 24, 30, 0.78)' : 'rgba(242, 243, 247, 0.84)'
                );
            }

            if (this._liquidGlass)
                this._liquidGlass.setDarkMode(isDark);

            // Sync GTK4 (~/.config/gtk-4.0) so Libadwaita apps match the theme
            const srcGtk4 = `/usr/share/themes/${gtkTheme}/gtk-4.0`;
            const dstGtk4 = GLib.build_filenamev([GLib.get_user_config_dir(), 'gtk-4.0']);
            if (GLib.file_test(srcGtk4, GLib.FileTest.IS_DIR)) {
                GLib.spawn_command_line_async(
                    `sh -c 'mkdir -p "${dstGtk4}" && cp -rf "${srcGtk4}/"* "${dstGtk4}/"'`
                );
            }
        } catch (_e) {
        } finally {
            this._syncingTheme = false;
        }
    }

    _applyScreenBrightness(val) {
        const clamped = Math.max(0.0, Math.min(1.0, val));
        // Real instant GPU brightness effect on Main.uiGroup (works on all desktops & VMs)
        const EFFECT_NAME = 'zeravos-brightness';
        if (clamped >= 0.99) {
            if (Main.uiGroup.get_effect(EFFECT_NAME))
                Main.uiGroup.remove_effect_by_name(EFFECT_NAME);
        } else {
            let fx = Main.uiGroup.get_effect(EFFECT_NAME);
            if (!fx) {
                fx = new Clutter.BrightnessContrastEffect();
                Main.uiGroup.add_effect_with_name(EFFECT_NAME, fx);
            }
            fx.set_brightness((clamped - 1.0) * 0.65);
        }

        // Also adjust hardware backlight if present (laptops)
        try {
            const blDir = Gio.File.new_for_path('/sys/class/backlight');
            if (blDir.query_exists(null)) {
                const pct = Math.max(10, Math.round(clamped * 100));
                GLib.spawn_command_line_async(`brightnessctl set ${pct}%`);
            }
        } catch (_e) {}
    }

    _initQuickSettings() {
        try {
            const qs = Main.panel.statusArea.quickSettings;
            if (!qs || this._qsIndicator)
                return;

            // Full-width (2-column) Screen Brightness slider matching Volume slider width
            const nativeBrightnessVisible = qs._brightness?.quickSettingsItems?.some(i => i.visible);
            if (!nativeBrightnessVisible) {
                const bSlider = new QuickSettings.QuickSlider({
                    iconName: 'display-brightness-symbolic',
                });
                bSlider.slider.accessible_name = 'Brilho da Tela';
                bSlider.slider.value = 1.0;
                bSlider.slider.connect('notify::value', () => {
                    this._applyScreenBrightness(bSlider.slider.value);
                });

                // Add with column span = 2 so it matches the full width of the Volume slider
                qs.menu.addItem(bSlider, 2);
                const volItem = qs._volumeOutput?.quickSettingsItems?.[0] || qs._volume?.quickSettingsItems?.[0];
                if (volItem && qs.menu._grid && volItem.get_parent() === qs.menu._grid) {
                    qs.menu._grid.set_child_above_sibling(bSlider, volItem);
                }
                this._brightnessSlider = bSlider;
            }

            // Quick toggle to open ZeravoOS Appearance (registered desktop app)
            const indicator = new QuickSettings.SystemIndicator();
            const appToggle = new QuickSettings.QuickToggle({
                title: 'Appearance',
                subtitle: 'Layouts & Efeitos',
                iconName: 'zeravos-appearance',
                toggleMode: false,
            });
            appToggle.connect('clicked', () => {
                try {
                    qs.menu.close();
                    const app = Shell.AppSystem.get_default().lookup_app('zeravos-appearance.desktop');
                    if (app) {
                        app.activate();
                    } else {
                        const info = Gio.DesktopAppInfo.new('zeravos-appearance.desktop');
                        if (info)
                            info.launch([], null);
                    }
                } catch (_e) {}
            });
            indicator.quickSettingsItems.push(appToggle);

            qs.addExternalIndicator(indicator);
            this._qsIndicator = indicator;
        } catch (_e) {
        }
    }

    disable() {
        if (this._snapPollTimer) {
            GLib.source_remove(this._snapPollTimer);
            this._snapPollTimer = 0;
        }
        this._hideSnapLayouts();
        this._wmPrefs = null;
        if (this._brightnessTimer) {
            GLib.source_remove(this._brightnessTimer);
            this._brightnessTimer = 0;
        }
        try {
            if (Main.uiGroup.get_effect('zeravos-brightness'))
                Main.uiGroup.remove_effect_by_name('zeravos-brightness');
        } catch (_e) {}
        if (this._brightnessSlider) {
            try { this._brightnessSlider.destroy(); } catch (_e) {}
            this._brightnessSlider = null;
        }
        if (this._qsIndicator) {
            try {
                this._qsIndicator.quickSettingsItems.forEach(item => item.destroy());
                this._qsIndicator.destroy();
            } catch (_e) {}
            this._qsIndicator = null;
        }
        if (this._hoverTimer) {
            GLib.source_remove(this._hoverTimer);
            this._hoverTimer = 0;
        }
        if (this._hideTimer) {
            GLib.source_remove(this._hideTimer);
            this._hideTimer = 0;
        }
        if (this._geomTimer) {
            GLib.source_remove(this._geomTimer);
            this._geomTimer = 0;
        }
        if (this._periodicGeomTimer) {
            GLib.source_remove(this._periodicGeomTimer);
            this._periodicGeomTimer = 0;
        }
        this._hidePreviewImmediate();
        this._destroyDockHoverPill();

        if (this._startupId) {
            Main.sessionMode.hasOverview = this._realHasOverview;
            Main.layoutManager.disconnect(this._startupId);
            this._startupId = 0;
        }
        if (this._extStateId) {
            Main.extensionManager.disconnect(this._extStateId);
            this._extStateId = 0;
        }
        if (this._colorSchemeId && this._ifaceSettings) {
            this._ifaceSettings.disconnect(this._colorSchemeId);
            this._colorSchemeId = 0;
        }
        if (this._liquidGlassId && this._ownSettings) {
            this._ownSettings.disconnect(this._liquidGlassId);
            this._liquidGlassId = 0;
        }
        if (this._liquidGlassTransparencyId && this._ownSettings) {
            this._ownSettings.disconnect(this._liquidGlassTransparencyId);
            this._liquidGlassTransparencyId = 0;
        }
        if (this._macMenuBarId && this._ownSettings) {
            this._ownSettings.disconnect(this._macMenuBarId);
            this._macMenuBarId = 0;
        }
        if (this._appMenuStyleId && this._ownSettings) {
            this._ownSettings.disconnect(this._appMenuStyleId);
            this._appMenuStyleId = 0;
        }
        if (this._macMenuBar) {
            try { this._macMenuBar.disable(); } catch (_e) {}
            this._macMenuBar = null;
        }
        if (this._startMenu) {
            try { this._startMenu.disable(); } catch (_e) {}
            this._startMenu = null;
        }
        if (this._liquidGlass) {
            try { this._liquidGlass.disable(); } catch (_e) {}
            this._liquidGlass = null;
        }
        for (const [obj, id] of this._signals) {
            try { obj.disconnect(id); } catch (_e) {}
        }
        this._signals = [];
        for (const [win, id] of this._winSignals) {
            try { win.disconnect(id); } catch (_e) {}
        }
        this._winSignals = [];
        this._ifaceSettings = null;
        this._ownSettings = null;
        this._d2dSettings = null;
    }
}
