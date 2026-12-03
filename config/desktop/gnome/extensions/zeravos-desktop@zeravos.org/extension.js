// ZeravoOS Desktop Extension:
// 1. Starts on the desktop with the Dock visible instead of the Activities overview.
// 2. Ensures only ONE dock (dash2dock-lite OR ubuntu-dock) is active at a time.
// 3. Keeps Dock / bottom bar, GTK, Icons, and Shell theme synced with system color-scheme.
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';

const D2D_UUID = 'dash2dock-lite@icedman.github.com';
const UBD_UUID = 'ubuntu-dock@ubuntu.com';
const STATE_ACTIVE = 1;

export default class ZeravoDesktopExtension extends Extension {
    enable() {
        this._syncingTheme = false;
        this._switchingDock = false;

        if (Main.layoutManager._startingUp) {
            this._realHasOverview = Main.sessionMode.hasOverview;
            Main.sessionMode.hasOverview = false;
            this._startupId = Main.layoutManager.connect('startup-complete', () => {
                Main.sessionMode.hasOverview = this._realHasOverview;
                Main.layoutManager.disconnect(this._startupId);
                this._startupId = 0;
            });
        }

        // Prevent dual-dock (ubuntu-dock + dash2dock-lite active simultaneously)
        this._extStateId = Main.extensionManager.connect('extension-state-changed', (_mgr, ext) => {
            if (this._switchingDock || !ext || ext.state !== STATE_ACTIVE)
                return;
            if (ext.uuid === UBD_UUID) {
                this._disableOtherDock(D2D_UUID);
            } else if (ext.uuid === D2D_UUID) {
                this._disableOtherDock(UBD_UUID);
            }
        });

        // If both happen to be active at startup, keep dash2dock-lite and disable ubuntu-dock
        const d2dExt = Main.extensionManager.lookup(D2D_UUID);
        const ubdExt = Main.extensionManager.lookup(UBD_UUID);
        if (d2dExt?.state === STATE_ACTIVE && ubdExt?.state === STATE_ACTIVE) {
            this._disableOtherDock(UBD_UUID);
        }

        // Sync Dock, GTK, Icon, and Shell themes whenever system color-scheme changes
        this._ifaceSettings = new Gio.Settings({schema_id: 'org.gnome.desktop.interface'});
        this._colorSchemeId = this._ifaceSettings.connect('changed::color-scheme', () => {
            this._syncSystemTheme();
        });
        this._syncSystemTheme();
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

    _syncSystemTheme() {
        if (this._syncingTheme || !this._ifaceSettings)
            return;
        this._syncingTheme = true;
        try {
            const scheme = this._ifaceSettings.get_string('color-scheme') || 'prefer-dark';
            const isDark = scheme.includes('dark');

            const gtkTheme = isDark ? 'WhiteSur-Dark' : 'WhiteSur-Light';
            const iconTheme = isDark ? 'WhiteSur-dark' : 'WhiteSur-light';

            if (this._ifaceSettings.get_string('gtk-theme') !== gtkTheme)
                this._ifaceSettings.set_string('gtk-theme', gtkTheme);
            if (this._ifaceSettings.get_string('icon-theme') !== iconTheme)
                this._ifaceSettings.set_string('icon-theme', iconTheme);

            const userTheme = this._trySettings('org.gnome.shell.extensions.user-theme');
            if (userTheme && userTheme.get_string('name') !== gtkTheme)
                userTheme.set_string('name', gtkTheme);

            const d2d = this._trySettings('org.gnome.shell.extensions.dash2dock-lite');
            if (d2d) {
                const bg = isDark ? [0.10, 0.10, 0.13, 0.76] : [0.94, 0.95, 0.97, 0.84];
                const border = isDark ? [1.0, 1.0, 1.0, 0.14] : [0.0, 0.0, 0.0, 0.12];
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

    disable() {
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
        this._ifaceSettings = null;
    }
}
