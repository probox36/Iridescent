// Static GTK4 transparency, extracted from Iridescence (styles.js, transparency step).
// Pure CSS generation: no GNOME Shell, no GJS, no runtime.
//
// It only turns the named surface colors into translucent fills and re-injects
// the opaque copies where readability needs them. No tint, outlines or shadows.

const SURFACES = /^(?:window_bg|view_bg|headerbar_(?:bg|backdrop)|(?:secondary_)?sidebar_(?:bg|backdrop))_color$/;

// null keeps the source untouched (fully opaque).
export const OPACITY = {opaque: null, airy: 65, dense: 90};

export function makeTransparentStyles(source, opacity = 65) {
    if (opacity === null || opacity === undefined)
        return source;
    if (![65, 90].includes(opacity))
        throw new Error(`Unknown transparency preset: ${opacity}`);
    return source.replace(/@define-color (\w+) ([^;]+);/g, (declaration, name, color) => {
        // Composite the card fill over a solid window so cards never go see-through.
        if (name === 'card_bg_color')
            return `${declaration}\n    @define-color iridescence_solid_card_bg_color ${color.replace(/rgba\(([^)]+), ([\d.]+)\)/g, 'mix(@iridescence_solid_window_bg_color, rgb($1), $2)')};`;
        if (!SURFACES.test(name)) return declaration;
        return `@define-color iridescence_solid_${name} ${color};\n    @define-color ${name} alpha(${color}, ${name === 'window_bg_color' ? opacity / 100 : name.includes('sidebar') ? 0.35 : 0.1});`;
    }) + `
popover, dialog-host > dialog, window.dialog, window.messagedialog, window.nautilus-file-chooser,
overlay-split-view > .background, overlay-split-view > .overlay-pane {
    --window-bg-color: @iridescence_solid_window_bg_color;
    --view-bg-color: @iridescence_solid_view_bg_color;
    --headerbar-bg-color: @iridescence_solid_headerbar_bg_color;
    --headerbar-backdrop-color: @iridescence_solid_headerbar_backdrop_color;
    --sidebar-bg-color: @iridescence_solid_sidebar_bg_color;
    --sidebar-backdrop-color: @iridescence_solid_sidebar_backdrop_color;
    --secondary-sidebar-bg-color: @iridescence_solid_secondary_sidebar_bg_color;
    --secondary-sidebar-backdrop-color: @iridescence_solid_secondary_sidebar_backdrop_color;
}
window.view { background-color: alpha(@iridescence_solid_view_bg_color, ${opacity / 100}); }
window.nautilus-file-chooser { background-color: @iridescence_solid_window_bg_color; }
window.nautilus-file-chooser.view { background-color: @iridescence_solid_view_bg_color; }
.resources-columnview { background-color: @view_bg_color; }
.floating-bar, .floating-bar:backdrop { background-color: @iridescence_solid_view_bg_color; }
:root { --card-bg-color: @iridescence_solid_card_bg_color; }
scale:not(.color) > trough > slider, switch > slider { --view-bg-color: @iridescence_solid_view_bg_color; }
button.opaque, menubutton.opaque, splitbutton.opaque { --window-bg-color: @iridescence_solid_window_bg_color; }
banner, infobar { --window-bg-color: @iridescence_solid_window_bg_color; --sidebar-bg-color: @iridescence_solid_sidebar_bg_color; --secondary-sidebar-bg-color: @iridescence_solid_secondary_sidebar_bg_color; }
dnd tab { --headerbar-bg-color: @iridescence_solid_headerbar_bg_color; }
`;
}
