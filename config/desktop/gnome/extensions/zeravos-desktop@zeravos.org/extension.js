// ZeravoOS Desktop: start on the desktop (with the Dock visible) instead of the GNOME Activities overview.
// Ubuntu Dock normally does this; since ZeravoOS replaces it with Dash2Dock Animated, we do it here.
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';

export default class ZeravoDesktopExtension extends Extension {
    enable() {
        if (!Main.layoutManager._startingUp)
            return;
        this._realHasOverview = Main.sessionMode.hasOverview;
        Main.sessionMode.hasOverview = false;
        this._startupId = Main.layoutManager.connect('startup-complete', () => {
            Main.sessionMode.hasOverview = this._realHasOverview;
            Main.layoutManager.disconnect(this._startupId);
            this._startupId = 0;
        });
    }

    disable() {
        if (this._startupId) {
            Main.sessionMode.hasOverview = this._realHasOverview;
            Main.layoutManager.disconnect(this._startupId);
            this._startupId = 0;
        }
    }
}
