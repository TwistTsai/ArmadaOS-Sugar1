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

const curves = [{ data: "relaxed", label: "静音" }, { data: "moderate", label: "均衡" }, { data: "aggressive", label: "强冷" }];
function Controls() {
    const [s, set] = SP_REACT.useState(), [error, err] = SP_REACT.useState(""), [busy, work] = SP_REACT.useState(false);
    async function read() { try {
        set(await call("status"));
    }
    catch (e) {
        err(String(e));
    } }
    SP_REACT.useEffect(() => { if (busy)
        return; read(); const id = setInterval(read, 3000); return () => clearInterval(id); }, [busy]);
    async function change(key, value) { work(true); err(""); try {
        set(await call("change", key, value));
    }
    catch (e) {
        err(String(e));
    }
    finally {
        work(false);
    } }
    return SP_JSX.jsxs(SP_JSX.Fragment, { children: [SP_JSX.jsxs(DFL.PanelSection, { title: "\u53CC\u5C4F\u663E\u793A", children: [SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.ToggleField, { label: "\u5C0F\u5C4F Plasma \u684C\u9762", description: s?.ready ? "仅本次游戏会话生效，重启默认关闭" : "等待 Gamescope 分配小屏", disabled: busy || !s || (!s.ready && !s.enabled), checked: !!s?.enabled, onChange: v => change("screen", v ? "on" : "off") }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.Field, { label: "\u8DDF\u968F\u624B\u67C4\u65B9\u5411", children: s?.side }) })] }), SP_JSX.jsxs(DFL.PanelSection, { title: "\u98CE\u6247\u7B56\u7565", children: [SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsxs(DFL.Field, { label: s?.profile || "读取中", children: [s?.temp, " \u00B0C \u00B7 ", s?.rpm, " RPM \u00B7 PWM ", s?.pwm] }) }), SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx(DFL.Field, { label: "\u5F53\u524D\u6027\u80FD\u6863\u7684\u6E29\u63A7\u66F2\u7EBF", description: "\u9759\u97F3 51 \u00B7 \u5747\u8861 72 \u00B7 \u5F3A\u51B7 96\uFF0C\u968F\u6E29\u5EA6\u81EA\u52A8\u63D0\u901F", childrenLayout: "below", children: SP_JSX.jsx(DFL.Dropdown, { disabled: busy || !s || !!s.warning, rgOptions: curves, selectedOption: s?.curve, onChange: v => change("fan", v.data) }) }) }), (error || s?.warning) && SP_JSX.jsx(DFL.PanelSectionRow, { children: SP_JSX.jsx("div", { style: { color: "#ffb490" }, children: error || s?.warning }) })] })] });
}
var index = definePlugin(() => ({ name: "Sugar Control", titleView: SP_JSX.jsx("div", { children: "Sugar Control" }), content: SP_JSX.jsx(Controls, {}), icon: SP_JSX.jsxs("svg", { width: "22", height: "22", viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: "2", children: [SP_JSX.jsx("rect", { x: "2", y: "2", width: "20", height: "11", rx: "2" }), SP_JSX.jsx("rect", { x: "6", y: "16", width: "12", height: "6", rx: "1" })] }) }));

export { index as default };
//# sourceMappingURL=index.js.map
