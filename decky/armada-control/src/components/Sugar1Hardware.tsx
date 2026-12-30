import { call } from "@decky/api";
import { PanelSection } from "@decky/ui";
import { useEffect, useRef, useState } from "react";
import { getCurrentLocale } from "../i18n";
import { ButtonRow, ReadOnlyRow, SelectEdit, SupportingText, ToggleRow } from "./widgets";

type Hardware = {
  deep: boolean; canDeep: boolean; lastSleep: string; longSleep?: string;
  sleepGroup?: {
    ended: string; count: number; unknown: number;
    sleeping: number; awake: number; sleepUah: number | null; awakeUah: number | null;
    startPct: number | null; endPct: number | null;
  } | null;
  battery?: {
    volts: number | null; ma: number | null; watts: number | null; usbWatts: number | null;
    health: number | null; cycles: number | null; fullMah: number | null; minutes: number | null;
    toLimit?: number | null; windowSeconds?: number; status?: string;
  };
  limit: number; start: number; bypass: boolean; online: boolean;
  percent: number; batteryTemp: number; haptic: number; motor: boolean; mirror: boolean;
  auto: boolean; profile: string; temp: number; ssc: boolean;
};
type Key = "profile" | "status" | "auto" | "mirror" | "deep" | "limit" | "bypass" | "haptic";
type Value = string | boolean | number | null;
const options = (values: number[]) => values.map(data => ({ data: String(data), label: data + "%" }));

export function Sugar1Hardware() {
  const [state, set] = useState<Hardware>();
  const [error, warn] = useState("");
  const [busy, lock] = useState(false);
  const pending = useRef(false);
  const text = (zh: string, en: string) => getCurrentLocale().startsWith("zh") ? zh : en;
  const group = state?.sleepGroup;
  function interval(seconds: number, uah: number | null) {
    const duration = Math.floor(seconds / 3600) + "h " + Math.floor(seconds / 60) % 60 + "m " + seconds % 60 + "s";
    if (uah == null || uah < 0 || seconds < 60) return duration;
    return duration + " · " + (uah / 1000).toFixed(1) + " mAh · " + (uah * 3.6 / seconds).toFixed(1) + " mA";
  }
  async function update(key: Key = "status", value: Value = null, poll = false) {
    if (pending.current) return;
    pending.current = true;
    if (!poll) lock(true);
    try {
      set(await call<[Key, Value], Hardware>("sugar1_hardware", key, value));
      if (!poll) warn("");
    } catch (e) {
      warn(String(e));
    } finally {
      pending.current = false;
      if (!poll) lock(false);
    }
  }
  useEffect(() => {
    void update();
    const timer = setInterval(() => void update("status", null, true), 12000);
    return () => clearInterval(timer);
  }, []);
  const b = state?.battery;
  const minutes = b?.toLimit ?? b?.minutes;
  return <PanelSection title={text("Sugar 1 硬件", "Sugar 1 hardware")}>
    {error && <SupportingText className="armada-note-error">{error}</SupportingText>}
    {state && <>
      <ReadOnlyRow label={text("整机状态", "System")}
        description={state.profile+" · SoC "+state.temp+" °C · "+text("电池 ", "Battery ")+state.percent+"% / "+state.batteryTemp+" °C"} />
      <SelectEdit label={text("性能模式", "Power mode")}
        description={text("省电与均衡使用原厂 schedutil 参数。性能沿用 Armada 调度。自动按温度和电量切换省电、均衡。", "Eco and Balanced use Sugar 1 schedutil settings. Performance uses Armada. Auto selects Eco or Balanced based on heat and charge.")}
        value={state.auto ? "auto" : state.profile}
        options={[
          { data: "eco", label: text("省电", "Eco") },
          { data: "balanced", label: text("均衡", "Balanced") },
          { data: "performance", label: text("性能", "Performance") },
          { data: "auto", label: text("自动", "Auto") },
        ]}
        disabled={busy} onChange={v => v === "auto" ? update("auto", true) : update("profile", v)} />
      {b && <>
        <ReadOnlyRow label={text("电池功率", "Battery power")}
          description={[
            b.watts != null && (b.watts < 0 ? text("放电 ", "Discharging ") : b.watts > 0 ? text("充电 ", "Charging ") : "") + Math.abs(b.watts).toFixed(2) + " W",
            b.volts != null && b.volts + " V", b.ma != null && b.ma + " mA"
          ].filter(Boolean).join(" · ") || "—"} />
        {state.online && <ReadOnlyRow label={text("USB 输入", "USB input")}
          description={(b.usbWatts == null ? "—" : b.usbWatts.toFixed(2) + " W") +
            (state.bypass ? text(" · 已限制充电电流", " · Charge current limited") : "")} />}
        {minutes != null && <ReadOnlyRow label={b?.toLimit != null
          ? text("预计充至 " + state.limit + "%", "Time to " + state.limit + "%")
          : text("预计剩余续航", "Estimated runtime")}
          description={Math.floor(minutes / 60) + " h " + minutes % 60 + " min · " +
            (b.windowSeconds && b.windowSeconds >= 5
              ? text("近 " + b.windowSeconds + " 秒平均", b.windowSeconds + " s average")
              : text("当前电流", "Current draw"))} />}
        {state.online && !state.bypass && minutes == null && state.percent >= state.limit &&
          b.status !== "Charging" && <ReadOnlyRow label={text("充电状态", "Charging status")}
            description={text("已达充电上限，降至 " + state.start + "% 后恢复充电",
              "Charge limit reached. Charging resumes at " + state.start + "%.")} />}
        <ReadOnlyRow label={text("电池健康度", "Battery health")}
          description={[(b.health ?? "—") + "%", b.cycles != null && b.cycles + text(" 次循环", " cycles"),
            b.fullMah != null && b.fullMah + " mAh"].filter(Boolean).join(" · ")} />
      </>}
      <SelectEdit label={text("充电上限", "Charge limit")}
        description={text("恢复充电阈值 ", "Charge resumes at ")+state.start+"%"}
        value={String(state.limit)} options={options([60,70,80,90,100])} disabled={busy || state.bypass}
        onChange={v => update("limit",Number(v))} />
      <ToggleRow label={text("旁路供电", "Bypass charging")}
        description={text("接入 USB 且电量至少 25% 时可开启。拔线、休眠或电量降至 20% 自动退出。", "Requires USB and 25% battery. Ends on unplug, sleep or 20% battery.")}
        value={state.bypass} disabled={busy || (!state.bypass && (!state.online || state.percent<25))} onChange={v => update("bypass",v)} />
      {state.motor && <SelectEdit label={text("机身线性马达强度", "Chassis haptic strength")}
        value={String(state.haptic)} options={options([0,25,50,75,100])} disabled={busy} onChange={v => update("haptic",Number(v))} />}
      {state.motor && <ToggleRow label={text("跟随手柄振动", "Follow gamepad rumble")}
        description={text("机身马达跟随内置手柄的振动强度和时长，强度设为 0 可静音。", "Mirror the built-in gamepad’s rumble strength and duration. Set strength to 0 to mute.")}
        value={state.mirror} disabled={busy} onChange={v => update("mirror",v)} />}
      {state.canDeep && <ToggleRow label={text("深度休眠（实验）", "Deep suspend (experimental)")}
        description={text("下次休眠生效。关闭时使用 s2idle。", "Applies on next suspend. Off uses s2idle.")}
        value={state.deep} disabled={busy} onChange={v => update("deep",v)} />}
      {state.lastSleep && <ReadOnlyRow label={text("上次休眠", "Last sleep")} description={state.lastSleep} />}
      {state.longSleep && state.longSleep !== state.lastSleep &&
        <ReadOnlyRow label={text("最近一次长休眠（≥1 小时）", "Last long sleep (≥1 h)")} description={state.longSleep} />}
      {group && <>
        <ReadOnlyRow label={text("最近一次分段待机", "Last interrupted standby")}
          description={group.ended + (group.startPct != null && group.endPct != null ? " · " + group.startPct + "% → " + group.endPct + "%" : "")
            + text(" · 休眠 " + group.count + " 次，唤醒来源未知 " + group.unknown + " 次",
              " · " + group.count + " sleeps, " + group.unknown + " unknown wake sources")} />
        <ReadOnlyRow label={text("累计休眠", "Total asleep")} description={interval(group.sleeping, group.sleepUah)} />
        <ReadOnlyRow label={text("期间清醒", "Awake between sleeps")} description={interval(group.awake, group.awakeUah)} />
        <SupportingText>{text("合并间隔不超过 20 分钟的离电休眠。", "Groups unplugged sleeps up to 20 minutes apart.")}</SupportingText>
      </>}
      <ReadOnlyRow label={text("传感器配置", "Motion sensor registry")}
        description={state.ssc ? text("已加载。体感需开启内置手柄接管并选择 Steam Deck 或 DualSense。", "Loaded. Enable takeover and select Steam Deck or DualSense for motion.") : text("等待 SSC", "Waiting for SSC")} />
    </>}
    <ButtonRow disabled={busy} onClick={() => void update()}>{text("刷新状态", "Refresh status")}</ButtonRow>
  </PanelSection>;
}
