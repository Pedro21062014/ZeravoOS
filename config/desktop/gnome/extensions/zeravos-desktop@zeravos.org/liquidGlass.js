/**
 * ZeravoOS Liquid Glass Engine — Optical Refraction & Specular Rim Shader
 *
 * Implements Apple-style Liquid Glass (convex edge lensing, chromatic dispersion,
 * Fresnel specular rim highlights, vibrancy boost, crystal-clear center) for
 * GNOME Shell 46 surfaces: Dock, Quick Settings, Calendar/Notifications,
 * context/panel PopupMenus, Dock window previews, and Snap Layouts.
 */
import Clutter from 'gi://Clutter';
import GLib from 'gi://GLib';
import GObject from 'gi://GObject';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';

const D2D_UUID = 'dash2dock-lite@icedman.github.com';

const LIQUID_GLASS_GLSL = `
uniform sampler2D tex;
uniform float u_width;
uniform float u_height;
uniform float u_radius;
uniform float u_bezel;
uniform float u_dark;
uniform float u_refract;
uniform float u_transparency;
uniform float u_tint_boost;

void main() {
    vec2 uv = cogl_tex_coord_in[0].st;
    vec2 size = vec2(max(u_width, 2.0), max(u_height, 2.0));
    vec2 halfSize = size * 0.5;
    vec2 p = (uv - 0.5) * size;
    float r = clamp(u_radius, 2.0, min(halfSize.x, halfSize.y) - 0.5);

    // Rounded-rectangle signed distance field (negative inside)
    vec2 q = abs(p) - (halfSize - vec2(r));
    float d = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r;

    // Anti-aliased shape mask
    float mask = 1.0 - smoothstep(-1.1, 0.6, d);
    if (mask <= 0.001) {
        cogl_color_out = vec4(0.0);
        return;
    }

    // Analytical outward normal of the rounded-rect SDF
    vec2 grad;
    if (q.x > 0.0 && q.y > 0.0) {
        grad = sign(p) * normalize(q);
    } else if (q.x > q.y) {
        grad = vec2(sign(p.x), 0.0);
    } else {
        grad = vec2(0.0, sign(p.y));
    }

    // Convex optical bezel profile (0 in crystal center, 1 at outer curved edge)
    float distFromEdge = max(-d, 0.0);
    float bezelW = min(u_bezel, min(halfSize.x, halfSize.y) * 0.45);
    float t = clamp(1.0 - distFromEdge / max(bezelW, 1.0), 0.0, 1.0);
    float slope = pow(t, 2.0);

    // Optical refraction: gentle lens magnification + convex edge bending
    vec2 magUV = (uv - 0.5) * 0.984 + 0.5;
    vec2 refractPx = -grad * (slope * bezelW * 0.78 * u_refract);
    vec2 baseUV = magUV + refractPx / size;

    // Subtle prismatic chromatic dispersion along curved glass rim
    vec2 dispUV = (-grad * slope * 2.6 * u_refract) / size;
    vec2 uvR = clamp(baseUV + dispUV, 0.002, 0.998);
    vec2 uvG = clamp(baseUV, 0.002, 0.998);
    vec2 uvB = clamp(baseUV - dispUV, 0.002, 0.998);

    vec3 sharpCol = vec3(
        texture2D(tex, uvR).r,
        texture2D(tex, uvG).g,
        texture2D(tex, uvB).b
    );

    // Minimal 4-tap optical micro-softening (crystal-clear Liquid Glass, NOT heavy blur)
    vec2 off = vec2(1.35) / size;
    vec3 softCol = (
        texture2D(tex, clamp(baseUV + vec2( off.x,  off.y), 0.002, 0.998)).rgb +
        texture2D(tex, clamp(baseUV + vec2(-off.x,  off.y), 0.002, 0.998)).rgb +
        texture2D(tex, clamp(baseUV + vec2( off.x, -off.y), 0.002, 0.998)).rgb +
        texture2D(tex, clamp(baseUV + vec2(-off.x, -off.y), 0.002, 0.998)).rgb
    ) * 0.25;

    vec3 col = mix(sharpCol, softCol, 0.26);

    // Vibrancy / color saturation lift through optical glass
    float luma = dot(col, vec3(0.299, 0.587, 0.114));
    col = mix(vec3(luma), col, 1.20);

    // User-configurable transparency + readability boost for text-heavy menus (Notifications/Calendar)
    vec3 tintColor = mix(vec3(0.95, 0.97, 0.99), vec3(0.06, 0.08, 0.13), u_dark);
    float transp = clamp(u_transparency, 0.10, 0.95);
    float baseAlpha = clamp(1.0 - transp * 0.80, 0.16, 0.90);
    float tintAlpha = clamp(baseAlpha + u_tint_boost, 0.18, 0.92);
    col = mix(col, tintColor, tintAlpha);

    // Refined specular rim highlights (subtle, never glaring white on corners)
    vec2 light1 = normalize(vec2(-0.62, -0.78));
    vec2 light2 = normalize(vec2( 0.58,  0.81));
    float spec1 = pow(max(dot(grad, light1), 0.0), 2.0);
    float spec2 = pow(max(dot(grad, light2), 0.0), 2.8);

    float thinRim = 1.0 - smoothstep(0.0, 1.45, distFromEdge);
    float broadSheen = pow(t, 3.0);
    float topGloss = pow(1.0 - uv.y, 3.0) * mix(0.07, 0.035, u_dark);

    // Subtle inner depth shadow just inside the curved rim
    float innerBand = smoothstep(0.8, 4.0, distFromEdge) * (1.0 - smoothstep(4.0, 11.0, distFromEdge));
    float innerShadow = innerBand * mix(0.04, 0.10, u_dark);

    vec3 specTint = mix(vec3(1.0, 1.0, 1.0), vec3(0.82, 0.90, 1.0), u_dark);
    float rimIntensity = thinRim * (0.16 + 0.30 * spec1 + 0.16 * spec2)
                       + broadSheen * (0.08 * spec1 + 0.04 * spec2);

    col += specTint * rimIntensity * mix(0.65, 0.50, u_dark);
    col += vec3(1.0) * topGloss;
    col -= vec3(innerShadow);

    // Delicate outer hairline in light mode for crisp definition on white surfaces
    float outerHairline = (1.0 - smoothstep(0.0, 1.0, distFromEdge)) * (1.0 - u_dark) * 0.09;
    col -= vec3(outerHairline);

    col = clamp(col, 0.0, 1.0);
    cogl_color_out = vec4(col * mask, mask);
}
`;

export const LiquidGlassEffect = GObject.registerClass(
    class ZeravoLiquidGlassEffect extends Clutter.ShaderEffect {
        _init() {
            super._init({shader_type: Clutter.ShaderType.FRAGMENT_SHADER});
            this._vals = {};
            this.set_shader_source(LIQUID_GLASS_GLSL);
            this.updateParams(200, 64, 18, 20, true, 1.0, 0.55, 0.0);
        }

        _setFloat(name, val) {
            let f = Number(val);
            if (!Number.isFinite(f))
                f = 0.0;
            // GJS marshals exact integer JS numbers as G_TYPE_INT; nudge by 1e-5 to guarantee float
            if (Math.floor(f) === f)
                f += 1e-5;
            if (this._vals[name] !== f) {
                this._vals[name] = f;
                this.set_uniform_value(name, f);
            }
        }

        updateParams(width, height, radius, bezel, isDark, refract = 1.0, transparency = 0.55, tintBoost = 0.0) {
            this._setFloat('u_width', Math.max(2, width));
            this._setFloat('u_height', Math.max(2, height));
            this._setFloat('u_radius', Math.max(2, radius));
            this._setFloat('u_bezel', Math.max(4, bezel));
            this._setFloat('u_dark', isDark ? 1.0 : 0.0);
            this._setFloat('u_refract', refract);
            this._setFloat('u_transparency', Math.max(0.10, Math.min(0.95, transparency)));
            this._setFloat('u_tint_boost', Math.max(0.0, Math.min(0.55, tintBoost)));
        }

        vfunc_paint_target(paintNode, paintContext) {
            this.set_uniform_value('tex', 0);
            if (paintNode && paintContext)
                super.vfunc_paint_target(paintNode, paintContext);
            else if (paintNode)
                super.vfunc_paint_target(paintNode);
            else
                super.vfunc_paint_target();
        }
    }
);

export class LiquidGlassManager {
    constructor(extension) {
        this._ext = extension;
        this._enabled = false;
        this._isDark = true;
        this._transparency = 0.55;
        this._layers = new Map(); // hostActor -> layer record
        this._patchedMenus = new Set();
        this._origMenuOpen = null;
        this._origMenuClose = null;
        this._stageUpdateId = 0;
        this._dockPollId = 0;
    }

    get enabled() {
        return this._enabled;
    }

    setTransparency(val) {
        const clamped = Math.max(0.10, Math.min(0.95, Number(val) || 0.72));
        this._transparency = clamped;
        for (const rec of this._layers.values()) {
            rec.dirty = true;
        }
    }

    setDarkMode(isDark) {
        this._isDark = !!isDark;
        for (const rec of this._layers.values()) {
            rec.dirty = true;
            for (const styled of rec.styledActors) {
                try {
                    if (this._isDark)
                        styled.remove_style_class_name('zeravos-liquid-glass-light');
                    else
                        styled.add_style_class_name('zeravos-liquid-glass-light');
                } catch (_e) {}
            }
        }
    }

    enable(isDark) {
        this._isDark = !!isDark;
        if (this._enabled)
            return;
        this._enabled = true;

        this._patchPopupMenus();

        this._stageUpdateId = global.stage.connect('before-update', () => {
            this._syncAllLayers();
        });

        this._attachDocks();
        this._dockPollId = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 1200, () => {
            if (!this._enabled)
                return GLib.SOURCE_REMOVE;
            this._attachDocks();
            return GLib.SOURCE_CONTINUE;
        });

        this._scanOpenPanelMenus();
    }

    disable() {
        if (!this._enabled)
            return;
        this._enabled = false;

        if (this._dockPollId) {
            GLib.source_remove(this._dockPollId);
            this._dockPollId = 0;
        }
        if (this._stageUpdateId) {
            try { global.stage.disconnect(this._stageUpdateId); } catch (_e) {}
            this._stageUpdateId = 0;
        }

        this._unpatchPopupMenus();

        for (const host of Array.from(this._layers.keys())) {
            this.detach(host);
        }
        this._layers.clear();
    }

    attach(host, opts = {}) {
        if (!this._enabled || !host)
            return null;
        if (this._layers.has(host))
            return this._layers.get(host);

        const belowActor = opts.belowActor || host;
        const parent = opts.parent || belowActor.get_parent();
        if (!parent)
            return null;

        const container = new St.Widget({
            name: 'zeravos-liquid-glass',
            reactive: false,
            clip_to_allocation: true,
        });

        const bgLayer = new Clutter.Actor({reactive: false});
        const bgSource = this._getBackgroundActor();
        const bgClone = new Clutter.Clone({
            source: bgSource || Main.layoutManager._backgroundGroup,
            reactive: false,
        });
        bgLayer.add_child(bgClone);

        const winLayer = new Clutter.Actor({reactive: false});
        container.add_child(bgLayer);
        container.add_child(winLayer);

        const effect = new LiquidGlassEffect();
        container.add_effect_with_name('liquid-glass', effect);

        try {
            parent.insert_child_below(container, belowActor);
        } catch (_e) {
            try {
                parent.add_child(container);
                parent.set_child_below_sibling(container, belowActor);
            } catch (_e2) {
                container.destroy();
                return null;
            }
        }

        const destroyId = host.connect('destroy', () => {
            this.detach(host);
        });

        const styledActors = opts.styledActors || (opts.transparentHost ? [host] : []);
        for (const a of styledActors) {
            try {
                a.add_style_class_name('zeravos-liquid-glass-surface');
                if (!this._isDark)
                    a.add_style_class_name('zeravos-liquid-glass-light');
            } catch (_e) {}
        }

        const rec = {
            host,
            belowActor,
            parent,
            container,
            bgClone,
            winLayer,
            winClones: new Map(),
            effect,
            destroyId,
            radius: opts.radius ?? null,
            bezel: opts.bezel ?? 22,
            refract: opts.refract ?? 1.0,
            opacitySource: opts.opacitySource || belowActor,
            styledActors,
            boxPointer: opts.boxPointer || null,
            isDock: !!opts.isDock,
            padX: opts.padX ?? 0,
            padY: opts.padY ?? 0,
            tintBoost: opts.tintBoost ?? 0.0,
            subtractMargins: !!opts.subtractMargins,
            lastKey: '',
            lastW: 0,
            lastH: 0,
            lastX: 0,
            lastY: 0,
            lastWinSyncUs: 0,
            dirty: true,
        };

        if (rec.boxPointer) {
            try { rec.boxPointer.add_style_class_name('zeravos-liquid-glass-boxpointer'); } catch (_e) {}
        }

        this._layers.set(host, rec);
        this._syncLayer(rec);
        return rec;
    }

    _getBackgroundActor() {
        try {
            const bgGroup = Main.layoutManager._backgroundGroup;
            if (!bgGroup)
                return null;
            const n = bgGroup.get_n_children();
            if (n > 0)
                return bgGroup.get_child_at_index(0);
            return bgGroup;
        } catch (_e) {
            return null;
        }
    }

    detach(host) {
        const rec = this._layers.get(host);
        if (!rec)
            return;
        this._layers.delete(host);
        try {
            if (rec.destroyId)
                host.disconnect(rec.destroyId);
        } catch (_e) {}
        for (const a of rec.styledActors) {
            try {
                a.remove_style_class_name('zeravos-liquid-glass-surface');
                a.remove_style_class_name('zeravos-liquid-glass-light');
            } catch (_e) {}
        }
        if (rec.boxPointer) {
            try { rec.boxPointer.remove_style_class_name('zeravos-liquid-glass-boxpointer'); } catch (_e) {}
        }
        rec.winClones.clear();
        try { rec.container.destroy(); } catch (_e) {}
    }

    _attachDocks() {
        try {
            const ext = Main.extensionManager.lookup(D2D_UUID);
            const docks = ext?.stateObj?.docks;
            if (!docks)
                return;
            for (const dock of docks) {
                const bg = dock?._background;
                const dockParent = dock?.get_parent?.();
                if (!bg || !dockParent || this._layers.has(bg))
                    continue;
                // Place glass as sibling below dock in dockParent so resizing glass never triggers dock relayout flicker
                this.attach(bg, {
                    parent: dockParent,
                    belowActor: dock,
                    opacitySource: bg,
                    bezel: 20,
                    refract: 1.0,
                    tintBoost: 0.0,
                    isDock: true,
                    transparentHost: false,
                    subtractMargins: false,
                });
            }
        } catch (_e) {}
    }

    _patchPopupMenus() {
        if (this._origMenuOpen)
            return;
        const mgr = this;
        this._origMenuOpen = PopupMenu.PopupMenu.prototype.open;
        this._origMenuClose = PopupMenu.PopupMenu.prototype.close;

        PopupMenu.PopupMenu.prototype.open = function (animate) {
            const ret = mgr._origMenuOpen.call(this, animate);
            try {
                if (mgr._enabled)
                    mgr._attachPopupMenu(this);
            } catch (_e) {}
            return ret;
        };

        PopupMenu.PopupMenu.prototype.close = function (animate) {
            return mgr._origMenuClose.call(this, animate);
        };
    }

    _unpatchPopupMenus() {
        if (this._origMenuOpen) {
            PopupMenu.PopupMenu.prototype.open = this._origMenuOpen;
            this._origMenuOpen = null;
        }
        if (this._origMenuClose) {
            PopupMenu.PopupMenu.prototype.close = this._origMenuClose;
            this._origMenuClose = null;
        }
        for (const menu of this._patchedMenus) {
            try {
                const target = menu.box || menu.actor?.bin;
                if (target)
                    this.detach(target);
            } catch (_e) {}
        }
        this._patchedMenus.clear();
    }

    _scanOpenPanelMenus() {
        try {
            const statusArea = Main.panel?.statusArea;
            if (!statusArea)
                return;
            for (const key of Object.keys(statusArea)) {
                const btn = statusArea[key];
                if (btn?.menu?.isOpen)
                    this._attachPopupMenu(btn.menu);
            }
        } catch (_e) {}
    }

    _attachPopupMenu(menu) {
        if (!menu || !menu.actor)
            return;
        const host = menu.box || menu.actor.bin;
        if (!host || this._layers.has(host))
            return;
        const actorParent = menu.actor.get_parent();
        if (!actorParent)
            return;

        this._patchedMenus.add(menu);

        const styledActors = [];
        if (menu.actor.bin)
            styledActors.push(menu.actor.bin);
        if (menu.box && menu.box !== menu.actor.bin)
            styledActors.push(menu.box);

        const isQuickSettings =
            menu.box?.has_style_class_name?.('quick-settings') ||
            menu.actor.bin?.has_style_class_name?.('quick-settings');
        const isDateMenu =
            menu.box?.has_style_class_name?.('datemenu-popover') ||
            menu.actor.bin?.has_style_class_name?.('datemenu-popover');

        const defaultRadius = isQuickSettings ? 22 : (isDateMenu ? 20 : 14);
        const bezel = isQuickSettings ? 20 : (isDateMenu ? 18 : 14);
        const padX = isQuickSettings ? 12 : (isDateMenu ? 10 : 10);
        const padY = isQuickSettings ? 12 : (isDateMenu ? 10 : 10);
        // Stronger readability veil on text-heavy Notifications/Calendar and menus
        const tintBoost = isDateMenu ? 0.34 : (isQuickSettings ? 0.22 : 0.24);

        this.attach(host, {
            parent: actorParent,
            belowActor: menu.actor,
            opacitySource: menu.actor,
            boxPointer: menu.actor,
            styledActors,
            radius: defaultRadius,
            bezel,
            refract: 0.92,
            padX,
            padY,
            tintBoost,
            // Only subtract outer CSS margins if host is BoxPointer.bin; menu.box never carries the 17px bottom margin
            subtractMargins: host === menu.actor.bin,
        });
    }

    _syncAllLayers() {
        if (!this._enabled)
            return;
        for (const rec of Array.from(this._layers.values())) {
            this._syncLayer(rec);
        }
    }

    _syncWindowClones(rec, gx, gy, gw, gh, force = false) {
        const nowUs = GLib.get_monotonic_time();
        if (!force && (nowUs - rec.lastWinSyncUs) < 120000)
            return;
        rec.lastWinSyncUs = nowUs;

        const {winLayer, winClones} = rec;
        const activeActors = new Set();

        if (!Main.overview.visible) {
            const actors = global.get_window_actors();
            for (const wa of actors) {
                if (!wa || !wa.visible || !wa.mapped)
                    continue;
                const mw = wa.meta_window;
                if (!mw || mw.minimized)
                    continue;
                const wx = wa.x;
                const wy = wa.y;
                const ww = wa.width;
                const wh = wa.height;
                // Only clone windows that actually overlap this glass surface
                if (wx + ww <= gx || wx >= gx + gw || wy + wh <= gy || wy >= gy + gh)
                    continue;

                activeActors.add(wa);
                let wc = winClones.get(wa);
                if (!wc) {
                    wc = new Clutter.Clone({source: wa, reactive: false});
                    winLayer.add_child(wc);
                    winClones.set(wa, wc);
                }
                const rx = Math.round(wx - gx);
                const ry = Math.round(wy - gy);
                const rw = Math.round(ww);
                const rh = Math.round(wh);
                if (wc.x !== rx || wc.y !== ry)
                    wc.set_position(rx, ry);
                if (wc.width !== rw || wc.height !== rh)
                    wc.set_size(rw, rh);
            }
        }

        // Remove clones for windows that closed, minimized, or moved away
        for (const [wa, wc] of Array.from(winClones.entries())) {
            if (!activeActors.has(wa)) {
                winClones.delete(wa);
                try { wc.destroy(); } catch (_e) {}
            }
        }
    }

    _syncLayer(rec) {
        const {host, container, bgClone, effect, parent, opacitySource} = rec;
        if (!host || !container)
            return;

        try {
            // Hide Dock Liquid Glass in App Grid / Overview so desktop wallpaper doesn't bleed through
            if (rec.isDock && Main.overview.visible) {
                if (container.visible)
                    container.hide();
                return;
            }

            const mapped = host.mapped && host.visible && (!opacitySource || opacitySource.visible);
            const op = opacitySource ? opacitySource.get_paint_opacity() : host.get_paint_opacity();

            if (!mapped || op <= 1) {
                if (container.visible)
                    container.hide();
                rec.lastKey = '';
                rec.lastW = 0;
                rec.lastH = 0;
                return;
            }

            const bgSource = this._getBackgroundActor();
            if (bgSource && bgClone.source !== bgSource)
                bgClone.source = bgSource;

            let [gx, gy] = host.get_transformed_position();
            let [gw, gh] = host.get_transformed_size();

            if (rec.subtractMargins) {
                try {
                    const node = host.get_theme_node();
                    const mTop = node.get_margin(St.Side.TOP) || 0;
                    const mRight = node.get_margin(St.Side.RIGHT) || 0;
                    const mBottom = node.get_margin(St.Side.BOTTOM) || 0;
                    const mLeft = node.get_margin(St.Side.LEFT) || 0;
                    gx += mLeft;
                    gy += mTop;
                    gw -= (mLeft + mRight);
                    gh -= (mTop + mBottom);
                } catch (_e) {}
            }

            if (rec.padX) {
                gx -= rec.padX;
                gw += rec.padX * 2;
            }
            if (rec.padY) {
                gy -= rec.padY;
                gh += rec.padY * 2;
            }

            if (!Number.isFinite(gx) || !Number.isFinite(gy) || gw < 4 || gh < 4) {
                if (container.visible)
                    container.hide();
                return;
            }

            if (!container.visible)
                container.show();

            // Position container relative to its parent
            let lx = gx;
            let ly = gy;
            if (parent !== global.stage && parent !== Main.uiGroup) {
                const [px, py] = parent.get_transformed_position();
                if (Number.isFinite(px) && Number.isFinite(py)) {
                    lx = gx - px;
                    ly = gy - py;
                }
            }

            const rlx = Math.round(lx);
            const rly = Math.round(ly);
            const rgw = Math.round(gw);
            const rgh = Math.round(gh);
            const rgx = Math.round(gx);
            const rgy = Math.round(gy);

            // Anti-flicker hysteresis: ignore 1-2px hover micro-jitter on open menus & dock so offscreen FBO is never reallocated mid-hover
            const jitterThresh = rec.isDock ? 2 : 3;
            const geomChanged =
                rec.lastW === 0 ||
                Math.abs(rlx - rec.lastX) >= jitterThresh ||
                Math.abs(rly - rec.lastY) >= jitterThresh ||
                Math.abs(rgw - rec.lastW) >= jitterThresh ||
                Math.abs(rgh - rec.lastH) >= jitterThresh;

            if (geomChanged) {
                rec.lastX = rlx;
                rec.lastY = rly;
                rec.lastW = rgw;
                rec.lastH = rgh;
                container.set_position(rlx, rly);
                container.set_size(rgw, rgh);
                bgClone.set_position(-rgx, -rgy);
                bgClone.set_size(global.stage.width, global.stage.height);
            }
            if (container.opacity !== op)
                container.opacity = op;

            // Sync intersecting application windows behind the glass (throttled to avoid per-frame flicker)
            this._syncWindowClones(rec, rec.lastX, rec.lastY, rec.lastW, rec.lastH, geomChanged);

            // Determine border radius from theme node or fallback
            let radius = rec.radius;
            if (radius === null) {
                try {
                    const node = host.get_theme_node();
                    const r = node.get_border_radius(St.Corner.TOPLEFT);
                    radius = (r && r > 1) ? r : (rec.isDock ? Math.min(22, rec.lastH * 0.34) : 16);
                } catch (_e) {
                    radius = rec.isDock ? Math.min(22, rec.lastH * 0.34) : 16;
                }
            }

            effect.updateParams(rec.lastW, rec.lastH, radius, rec.bezel, this._isDark, rec.refract, this._transparency, rec.tintBoost);
            rec.dirty = false;
        } catch (_e) {
            this.detach(host);
        }
    }
}
