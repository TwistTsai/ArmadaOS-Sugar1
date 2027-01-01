import type { BackendState } from "../hooks/useBackendState";
import type { Sugar1Status } from "../types";
import { sugar1Hardware } from "../backend";
import { PanelSection } from "@decky/ui";
import { type ReactNode, useEffect, useRef, useState } from "react";
import { getCurrentLocale, t } from "../i18n";
import { ButtonRow, ReadOnlyRow, SelectEdit, SupportingText, ToggleRow } from "./widgets";

import type { Sugar1HardwareState as Hardware, Sugar1HardwareKey as Key, Sugar1HardwareValue as Value } from "../types";
const options = (values: number[]) => values.map(data => ({ data: String(data), label: data + "%" }));

export function Sugar1Hardware({ performanceOnly = false, controller, gyro, sugar1 }: {
  performanceOnly?: boolean;
  controller?: boolean;
  gyro?: ReactNode;
  sugar1?: BackendState<Sugar1Status>;
}) {
  const sugar1Status = sugar1?.value;
  const [state, set] = useState<Hardware>();
  const [error, warn] = useState("");
  const [busy, lock] = useState(false);
  const pending = useRef(false);
  const text = (zh: string, en: string) => getCurrentLocale().startsWith("zh") ? zh : en;
  async function update(key: Key = "status", value: Value = null, poll = false) {
    if (pending.current) return;
    pending.current = true;
    if (!poll) lock(true);
    try {
      set(await sugar1Hardware(key, value));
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
  if (performanceOnly) return <PanelSection title="Sugar 1">
    {error && <SupportingText className="armada-note-error">{error}</SupportingText>}
    {state && (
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
    )}
  </PanelSection>;
  if (controller) return <>
    <PanelSection title={t("controller.gyroTitle")}>
      {error && <SupportingText className="armada-note-error">{error}</SupportingText>}
      {state && <SupportingText>{state.ssc
        ? text("传感器已加载。开启接管并选择 Steam Deck 或 DualSense 即可使用体感。", "Sensors loaded. Enable takeover and select Steam Deck or DualSense for motion.")
        : text("等待传感器加载", "Waiting for motion sensors")}</SupportingText>}
      {gyro}
    </PanelSection>
    {state?.motor && <PanelSection title={text("震动", "Vibration")}>
      <SelectEdit label={text("震动强度", "Vibration strength")}
        value={String(state.haptic)} options={options([0,25,50,75,100])} disabled={busy} onChange={v => update("haptic",Number(v))} />
      <ToggleRow label={text("跟随手柄震动", "Follow gamepad rumble")}
        description={text("机身马达跟随内置手柄的振动强度和时长，强度设为 0 可静音。", "Mirror the built-in gamepad’s rumble strength and duration. Set strength to 0 to mute.")}
        value={state.mirror} disabled={busy} onChange={v => update("mirror",v)} />
      {state.chassisOnlySupported && <ToggleRow label={text("仅使用机身线性马达", "Chassis motor only")}
        description={text("开启跟随手柄震动后可用。保留机身震动，关闭左右手柄马达。", "Requires rumble mirroring. Mutes the two grip motors.")}
        value={!!state.chassisOnly} disabled={busy || !state.mirror} onChange={v => update("chassisOnly", v)} />}
    </PanelSection>}
  </>;
  function chargingStatus(hw: Hardware) {
    if (hw.bypass) return text("旁路限流 100 mA", "Bypass limit 100 mA");
    if (hw.restoreDelayed) return text("尚未确认充电", "Charging unconfirmed");
    if (hw.restoring) return text("正在恢复充电", "Restoring charging");
    if (hw.battery?.status === "Charging" && (hw.battery.ma ?? 0) > 0) return text("充电中", "Charging");
    if (hw.battery?.status === "Full") return text("已充满", "Full");
    if (hw.start >= 50 && hw.percent >= hw.start) return text("等待起充阈值", "Above charge start threshold");
    return text("未充电", "Not charging");
  }
  return <PanelSection title={t("navigation.hardware")}>
    {error && <SupportingText className="armada-note-error">{error}</SupportingText>}
    {state && <>
      <SelectEdit label={text("充电上限", "Charge limit")}
        description={text("恢复充电阈值 ", "Charge resumes at ")+state.start+"%"}
        value={String(state.limit)} options={options([60,70,80,90,100])} disabled={busy || state.bypass}
        onChange={v => update("limit",Number(v))} />
      <ToggleRow label={text("旁路供电", "Bypass charging")}
        description={text("接入 USB 且电量至少 25% 时可开启。拔线、休眠或电量降至 20% 自动退出。", "Requires USB and 25% battery. Ends on unplug, sleep or 20% battery.")}
        value={state.bypass} disabled={busy || !!state.restoring || (!state.bypass && (!state.online || state.percent<25))} onChange={v => update("bypass",v)} />
      <ReadOnlyRow label={text("机身温度", "Device temperature")}
        description={["SoC " + state.temp + " °C", text("电池 ", "Battery ") + state.batteryTemp + " °C",
          text("风扇 ", "Fan ") + (sugar1Status?.rpm ?? "—") + " RPM"].join(" · ")} />
      {sugar1Status?.warning && <SupportingText className="armada-note-error">{sugar1Status.warning}</SupportingText>}
      {!sugar1Status && sugar1?.error && <SupportingText className="armada-note-error">{sugar1.error}</SupportingText>}
      {state.online && b && <ReadOnlyRow label={text("USB 输入", "USB input")}
        description={(b.usbWatts == null ? "—" : b.usbWatts.toFixed(2) + " W") + " · " + chargingStatus(state)} />}
      {state.online && state.restoreDelayed &&
        <ButtonRow disabled={busy} onClick={() => void update("bypass", false)}>
          {text("重试恢复充电", "Retry charging recovery")}
        </ButtonRow>}
    </>}
    <ButtonRow disabled={busy} onClick={() => void update()}>{text("刷新状态", "Refresh status")}</ButtonRow>
  </PanelSection>;
}
