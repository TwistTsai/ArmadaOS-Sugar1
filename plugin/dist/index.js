function toHSV(rgb) {
    const [r, g, b] = rgb.map(c => c / 255), v = Math.max(r, g, b), d = v - Math.min(r, g, b);
    const sector = !d ? 0 : v === r ? (g - b) / d : v === g ? 2 + (b - r) / d : 4 + (r - g) / d;
    return { h: (sector * 60 + 360) % 360, s: v ? d / v : 0, v };
}
function toRGB({ h, s, v }) {
    return [5, 3, 1].map(offset => {
        const k = (offset + h / 60) % 6;
        return Math.round(255 * v * (1 - s * Math.max(0, Math.min(k, 4 - k, 1))));
    });
}
function Wheel({ hsv, disabled, change }) {
    const { h, s, v } = hsv, theta = h * Math.PI / 180;
    function pick(e) {
        if (disabled || !e.isPrimary)
            return;
        const el = e.currentTarget;
        if (e.type === "pointerdown")
            el.setPointerCapture(e.pointerId);
        else if (!el.hasPointerCapture(e.pointerId))
            return;
        const rect = el.getBoundingClientRect();
        const x = 2 * (e.clientX - rect.left) / rect.width - 1, y = 2 * (e.clientY - rect.top) / rect.height - 1;
        const radius = Math.hypot(x, y);
        change({ h: radius < .02 ? h : (Math.atan2(x, -y) * 180 / Math.PI + 360) % 360, s: radius < .02 ? 0 : Math.min(1, radius), v });
    }
    return SP_JSX.jsxs(SP_JSX.Fragment, { children: [SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx("div", { style: { display: "flex", justifyContent: "center", padding: "12px 0", width: "100%" }, children: SP_JSX.jsxs("div", { "aria-label": "\u5706\u5F62\u8272\u76D8", onPointerDown: pick, onPointerMove: pick, style: { width: "min(176px, 85%)", aspectRatio: "1", borderRadius: "50%", position: "relative",
                            touchAction: "none", userSelect: "none", cursor: "crosshair", opacity: disabled ? 0.5 : 1,
                            background: "radial-gradient(circle closest-side, white, transparent), conic-gradient(red,yellow,lime,cyan,blue,magenta,red)" }, children: [SP_JSX.jsx("div", { style: { position: "absolute", inset: 0, borderRadius: "50%", background: "black", opacity: 1 - v, pointerEvents: "none" } }), SP_JSX.jsx("div", { style: { position: "absolute", pointerEvents: "none", width: 13, height: 13, border: "2px solid white",
                                    boxShadow: "0 0 0 1px #0009, inset 0 0 0 1px #0009", borderRadius: "50%", transform: "translate(-50%,-50%)",
                                    left: (50 + 50 * s * Math.sin(theta)) + "%", top: (50 - 50 * s * Math.cos(theta)) + "%" } })] }) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.SliderField, { label: "\u8272\u76F8", min: 0, max: 359, step: 1, value: Math.round(h) % 360, disabled: disabled, showValue: true, valueSuffix: "\u00B0", onChange: h => change({ ...hsv, h }) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.SliderField, { label: "\u9971\u548C\u5EA6", min: 0, max: 100, step: 1, value: Math.round(s * 100), disabled: disabled, showValue: true, valueSuffix: "%", onChange: n => change({ ...hsv, s: n / 100 }) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.SliderField, { label: "\u660E\u5EA6", min: 0, max: 100, step: 1, value: Math.round(v * 100), disabled: disabled, showValue: true, valueSuffix: "%", onChange: n => change({ ...hsv, v: n / 100 }) }) })] });
}

const manifest = {"name":"Sugar Control"};
const API_VERSION = 2;
const internalAPIConnection = window.__DECKY_SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED_deckyLoaderAPIInit;
if (!internalAPIConnection) {
    throw new Error('[@decky/api]: Failed to connect to the loader as as the loader API was not initialized. This is likely a bug in Decky Loader.');
}
let api;
try {
    api = internalAPIConnection.connect(API_VERSION, manifest.name);
}
catch {
    api = internalAPIConnection.connect(1, manifest.name);
    console.warn(`[@decky/api] Requested API version ${API_VERSION} but the running loader only supports version 1. Some features may not work.`);
}
if (api._version != API_VERSION) {
    console.warn(`[@decky/api] Requested API version ${API_VERSION} but the running loader only supports version ${api._version}. Some features may not work.`);
}
const call = api.call;
const definePlugin = (fn) => {
    return (...args) => {
        return fn(...args);
    };
};

const modes = ["自定义常亮", "怪兽初醒", "流光溢彩", "落日余晖", "七彩霓虹", "如梦似幻", "赛博朋克", "五彩斑斓", "绮丽极光", "冬日暖阳", "OXP 经典"].map((label, i) => ({ label, data: String(i - 1) }));
const levels = [1, 2, 3, 4].map(n => ({ label: n + " 档", data: String(n) }));
let draft = {};
const listeners = new Set();
function subscribe(fn) { listeners.add(fn); return () => { listeners.delete(fn); }; }
function edit(patch) {
    draft = { ...draft, ...patch };
    listeners.forEach(fn => fn());
}
const controlled = { controlled: true };
function Rings({ rgb, busy, apply }) {
    const current = SP_REACT.useSyncExternalStore(subscribe, () => draft);
    const mode = current.mode ?? rgb.mode, level = current.level ?? rgb.level;
    const hsv = current.hsv ?? toHSV(rgb.color);
    const color = toRGB(hsv);
    const hex = "#" + color.map(v => v.toString(16).padStart(2, "0")).join("").toUpperCase();
    const disabled = busy || !rgb.available;
    function select(patch) {
        edit(patch);
        if (rgb.on)
            void apply({ on: true, mode: draft.mode ?? rgb.mode, level: draft.level ?? rgb.level, color: rgb.color });
    }
    function send(on) {
        return apply(on ? { on, mode, level, color } : { on, mode: rgb.mode, level: rgb.level, color: rgb.color });
    }
    const info = !rgb.available ? "等待手柄连接" : rgb.saved ? "开灯时灯效和亮度即时生效，调色后请点应用。手柄不回传实际状态" : "尚未写入，当前灯光状态未知";
    return SP_JSX.jsxs(DFL.PanelSection, { title: "\u624B\u67C4\u706F\u5149", children: [SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ToggleField, { label: "\u6447\u6746\u706F\u73AF", description: info, checked: rgb.on, disabled: disabled, onChange: send }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.Field, { label: "\u706F\u6548", childrenLayout: "below", children: SP_JSX.jsx(DFL.Dropdown, { ...controlled, disabled: disabled, rgOptions: modes, selectedOption: String(mode), onChange: v => select({ mode: Number(v.data) }) }) }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.Field, { label: "\u4EAE\u5EA6", children: SP_JSX.jsx(DFL.Dropdown, { ...controlled, disabled: disabled, rgOptions: levels, selectedOption: String(level), onChange: v => select({ level: Number(v.data) }) }) }) }), mode === -1 && SP_JSX.jsxs(SP_JSX.Fragment, { children: [SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.Field, { label: "\u989C\u8272\u9884\u89C8", children: SP_JSX.jsxs("span", { style: { display: "inline-flex", alignItems: "center", gap: 8 }, children: [SP_JSX.jsx("span", { style: { background: hex, width: 32, height: 18, border: "1px solid #ffffff80", borderRadius: 4 } }), hex] }) }) }), SP_JSX.jsx(Wheel, { hsv: hsv, disabled: disabled, change: hsv => edit({ hsv }) })] }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx("div", { style: { width: "100%", display: "flex", justifyContent: "center" }, children: SP_JSX.jsx(DFL.DialogButton, { style: { width: "90%", minWidth: 0, textAlign: "center", justifyContent: "center" }, disabled: disabled, onClick: () => send(true), children: rgb.on ? "应用灯光设置" : "应用并开启灯光" }) }) }), !rgb.on && SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.DialogButton, { style: { display: "block", width: "90%", margin: "0 auto", textAlign: "center" }, disabled: disabled, onClick: () => send(false), children: "\u53D1\u9001\u5173\u706F\u6307\u4EE4" }) })] });
}
const curves = [{ data: "relaxed", label: "静音" }, { data: "moderate", label: "均衡" }, { data: "aggressive", label: "强冷" }];
function Controls() {
    const [s, set] = SP_REACT.useState(), [error, err] = SP_REACT.useState(""), [busy, work] = SP_REACT.useState(false);
    const sequence = SP_REACT.useRef(0);
    SP_REACT.useEffect(() => {
        if (busy)
            return;
        let active = true;
        async function read() {
            const id = ++sequence.current;
            try {
                const state = await call("status");
                if (active && id === sequence.current)
                    set(state);
            }
            catch (e) {
                if (active && id === sequence.current)
                    err(String(e));
            }
        }
        read();
        const id = setInterval(read, 3000);
        return () => { active = false; clearInterval(id); };
    }, [busy]);
    async function change(key, value) {
        ++sequence.current;
        work(true);
        err("");
        try {
            set(await call("change", key, value));
            return true;
        }
        catch (e) {
            err(String(e));
            return false;
        }
        finally {
            work(false);
        }
    }
    return SP_JSX.jsxs(SP_JSX.Fragment, { children: [SP_JSX.jsxs(DFL.PanelSection, { title: "\u53CC\u5C4F\u663E\u793A", children: [SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ToggleField, { label: "\u5C0F\u5C4F Plasma \u684C\u9762", description: s?.ready ? "展开自动开启，折叠自动关闭。手动设置保留至下次折叠、展开或重新进入游戏模式。" : "等待 Gamescope 分配小屏", disabled: busy || !s || (!s.ready && !s.enabled), checked: !!s?.enabled, onChange: v => change("screen", v ? "on" : "off") }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.Field, { label: "\u8DDF\u968F\u624B\u67C4\u65B9\u5411", children: s?.side }) })] }), s?.rgb && SP_JSX.jsx(Rings, { rgb: s.rgb, busy: busy, apply: cfg => change("rgb", cfg) }), error && SP_JSX.jsx(DFL.PanelSection, { children: SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx("div", { style: { color: "#ffb490" }, children: error }) }) }), SP_JSX.jsxs(DFL.PanelSection, { title: "\u98CE\u6247\u7B56\u7565", children: [SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsxs(DFL.Field, { label: s?.profile || "读取中", children: [s?.temp, " \u00B0C \u00B7 ", s?.rpm, " RPM \u00B7 PWM ", s?.pwm] }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.Field, { label: "\u5F53\u524D\u6027\u80FD\u6863\u7684\u6E29\u63A7\u66F2\u7EBF", description: "\u9759\u97F3 51 \u00B7 \u5747\u8861 72 \u00B7 \u5F3A\u51B7 96\uFF0C\u968F\u6E29\u5EA6\u81EA\u52A8\u63D0\u901F", childrenLayout: "below", children: SP_JSX.jsx(DFL.Dropdown, { disabled: busy || !s || !!s.warning, rgOptions: curves, selectedOption: s?.curve, onChange: v => change("fan", v.data) }) }) }), s?.warning && SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx("div", { style: { color: "#ffb490" }, children: s.warning }) })] })] });
}
var index = definePlugin(() => ({ name: "Sugar Control", titleView: SP_JSX.jsx("div", { children: "Sugar Control" }), content: SP_JSX.jsx(Controls, {}), icon: SP_JSX.jsxs("svg", { width: "22", height: "22", viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: "2", children: [SP_JSX.jsx("rect", { x: "2", y: "2", width: "20", height: "11", rx: "2" }), SP_JSX.jsx("rect", { x: "6", y: "16", width: "12", height: "6", rx: "1" })] }) }));

export { index as default };
//# sourceMappingURL=index.js.map
