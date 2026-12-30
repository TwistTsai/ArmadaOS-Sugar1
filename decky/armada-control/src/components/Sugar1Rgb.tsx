import { Field, PanelSection } from "@decky/ui";
import { useState, useSyncExternalStore } from "react";
import { setSugar1Rgb } from "../backend";
import type { BackendState } from "../hooks/useBackendState";
import { t } from "../i18n";
import type { Sugar1RgbConfig, Sugar1Status } from "../types";
import { ColorWheel, toHSV, toRGB } from "./ColorWheel";
import type { HSV } from "./ColorWheel";
import { LoadingState } from "./LoadingState";
import { ButtonRow, ControlRow, SectionDescription, SelectEdit, ToggleRow } from "./widgets";

const MODE_KEYS = [
  "sugar1.customMode",
  "sugar1.preset0",
  "sugar1.preset1",
  "sugar1.preset2",
  "sugar1.preset3",
  "sugar1.preset4",
  "sugar1.preset5",
  "sugar1.preset6",
  "sugar1.preset7",
  "sugar1.preset8",
  "sugar1.preset9",
] as const;

const LEVELS = [1, 2, 3, 4];

type Draft = { mode?: number; level?: number; hsv?: HSV };

let draft: Draft = {};
const listeners = new Set<() => void>();

function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => { listeners.delete(listener); };
}

function updateDraft(next: Draft) {
  draft = next;
  listeners.forEach((listener) => listener());
}

export function Sugar1Rgb({ status }: { status?: BackendState<Sugar1Status> }) {
  const currentDraft = useSyncExternalStore(subscribe, () => draft);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  if (!status || (status.loading && !status.value)) return <LoadingState label={t("common.loadingSettings")} />;
  if (!status.value) return <PanelSection>
    <SectionDescription>{status.error || t("sugar1.loadError")}</SectionDescription>
    <ButtonRow layout="below" bottomSeparator="none" onClick={() => { void status.refresh(); }}>{t("common.retry")}</ButtonRow>
  </PanelSection>;

  const rgb = status.value.rgb;
  const mode = currentDraft.mode ?? rgb.mode;
  const level = currentDraft.level ?? rgb.level;
  const hsv = currentDraft.hsv ?? toHSV(rgb.color);
  const color = toRGB(hsv);
  const hex = "#" + color.map((value) => value.toString(16).padStart(2, "0")).join("").toUpperCase();
  const disabled = busy || !rgb.available;

  const apply = async (config: Sugar1RgbConfig): Promise<boolean> => {
    if (busy) return false;
    setBusy(true);
    setError("");
    try {
      const updated = await setSugar1Rgb(config);
      status.setValue((current) => current ? { ...current, rgb: updated } : current);
      updateDraft({});
      return true;
    } catch (cause) {
      setError(String(cause));
      return false;
    } finally {
      setBusy(false);
    }
  };

  const select = (patch: Draft) => {
    const next = { ...currentDraft, ...patch };
    updateDraft(next);
    if (rgb.on) {
      void apply({
        on: true,
        mode: next.mode ?? rgb.mode,
        level: next.level ?? rgb.level,
        color: rgb.color,
      });
    }
  };

  const send = (on: boolean) => on
    ? apply({ on: true, mode, level, color })
    : apply({ on: false, mode: rgb.mode, level: rgb.level, color: rgb.color });

  const info = !rgb.available
    ? t("sugar1.waitingController")
    : rgb.saved ? t("sugar1.rgbSavedInfo") : t("sugar1.rgbUnknownInfo");

  return <PanelSection title={t("sugar1.rgbTitle")}>
    <ToggleRow
      label={t("sugar1.ring")}
      description={info}
      value={rgb.on}
      disabled={disabled}
      onChange={(on) => { void send(on); }}
    />
    <SelectEdit
      label={t("sugar1.effect")}
      value={String(mode)}
      options={MODE_KEYS.map((key, index) => ({ data: String(index - 1), label: t(key) }))}
      disabled={disabled}
      onChange={(value) => select({ mode: Number(value) })}
    />
    <SelectEdit
      label={t("common.brightness")}
      value={String(level)}
      options={LEVELS.map((value) => ({ data: String(value), label: t("sugar1.level", { n: value }) }))}
      disabled={disabled}
      bottomSeparator={mode === -1 ? "standard" : "none"}
      onChange={(value) => select({ level: Number(value) })}
    />
    {mode === -1 ? <>
      <ControlRow>
        <Field label={t("sugar1.colorPreview")} childrenLayout="below" bottomSeparator="standard">
          <span style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
            <span style={{ background: hex, width: 32, height: 18, border: "1px solid #ffffff80", borderRadius: 4 }} />
            {hex}
          </span>
        </Field>
      </ControlRow>
      <ColorWheel hsv={hsv} disabled={disabled} onChange={(next) => updateDraft({ ...currentDraft, hsv: next })} />
    </> : null}
    <ButtonRow
      variant="primary"
      layout="below"
      bottomSeparator={rgb.on ? "standard" : "none"}
      disabled={disabled}
      onClick={() => { void send(true); }}
    >
      {rgb.on ? t("sugar1.applySettings") : t("sugar1.applyAndTurnOn")}
    </ButtonRow>
    {!rgb.on ? <ButtonRow
      layout="below"
      bottomSeparator="none"
      disabled={disabled}
      onClick={() => { void send(false); }}
    >
      {t("sugar1.sendOff")}
    </ButtonRow> : null}
    {error || status.error ? <SectionDescription>{error || status.error}</SectionDescription> : null}
  </PanelSection>;
}
