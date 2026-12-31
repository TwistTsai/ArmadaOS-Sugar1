import type { PointerEvent } from "react";
import { ControlRow, SliderEdit } from "./widgets";
import { t } from "../i18n";

export type HSV = { h: number; s: number; v: number };

export function toHSV(rgb: readonly number[]): HSV {
  const [red, green, blue] = rgb.map((channel) => channel / 255);
  const value = Math.max(red, green, blue);
  const delta = value - Math.min(red, green, blue);
  const sector = !delta ? 0 : value === red ? (green - blue) / delta : value === green ? 2 + (blue - red) / delta : 4 + (red - green) / delta;
  return { h: (sector * 60 + 360) % 360, s: value ? delta / value : 0, v: value };
}

export function toRGB({ h, s, v }: HSV): [number, number, number] {
  return [5, 3, 1].map((offset) => {
    const k = (offset + h / 60) % 6;
    return Math.round(255 * v * (1 - s * Math.max(0, Math.min(k, 4 - k, 1))));
  }) as [number, number, number];
}

export function ColorWheel({ hsv, disabled, onChange }: {
  hsv: HSV;
  disabled: boolean;
  onChange: (value: HSV) => void;
}) {
  const { h, s, v } = hsv;
  const theta = h * Math.PI / 180;
  const pick = (event: PointerEvent<HTMLDivElement>) => {
    if (disabled || !event.isPrimary) return;
    const current = event.currentTarget;
    if (event.type === "pointerdown") current.setPointerCapture(event.pointerId);
    else if (!current.hasPointerCapture(event.pointerId)) return;
    const rect = current.getBoundingClientRect();
    const x = 2 * (event.clientX - rect.left) / rect.width - 1;
    const y = 2 * (event.clientY - rect.top) / rect.height - 1;
    const radius = Math.hypot(x, y);
    onChange({
      h: radius < 0.02 ? h : (Math.atan2(x, -y) * 180 / Math.PI + 360) % 360,
      s: radius < 0.02 ? 0 : Math.min(1, radius),
      v,
    });
  };

  return <>
    <ControlRow>
      <div style={{ display: "flex", justifyContent: "center", padding: "12px 0", width: "100%" }}>
        <div
          aria-label={t("sugar1.colorWheel")}
          onPointerDown={pick}
          onPointerMove={pick}
          style={{
            width: "min(176px, 85%)",
            aspectRatio: "1",
            borderRadius: "50%",
            position: "relative",
            touchAction: "none",
            userSelect: "none",
            cursor: "crosshair",
            opacity: disabled ? 0.5 : 1,
            background: "radial-gradient(circle closest-side, white, transparent), conic-gradient(red, yellow, lime, cyan, blue, magenta, red)",
          }}
        >
          <div style={{ position: "absolute", inset: 0, borderRadius: "50%", background: "black", opacity: 1 - v, pointerEvents: "none" }} />
          <div style={{
            position: "absolute",
            pointerEvents: "none",
            width: 13,
            height: 13,
            border: "2px solid white",
            boxShadow: "0 0 0 1px #0009, inset 0 0 0 1px #0009",
            borderRadius: "50%",
            transform: "translate(-50%, -50%)",
            left: (50 + 50 * s * Math.sin(theta)) + "%",
            top: (50 - 50 * s * Math.cos(theta)) + "%",
          }} />
        </div>
      </div>
    </ControlRow>
    <SliderEdit
      label={t("sugar1.hue")}
      value={Math.round(h) % 360}
      min={0}
      max={359}
      step={1}
      renderValue={(value) => `${value}°`}
      disabled={disabled}
      onChange={(next) => onChange({ ...hsv, h: next })}
    />
    <SliderEdit
      label={t("rgb.saturation")}
      value={Math.round(s * 100)}
      min={0}
      max={100}
      step={1}
      renderValue={(value) => `${value}%`}
      disabled={disabled}
      onChange={(next) => onChange({ ...hsv, s: next / 100 })}
    />
    <SliderEdit
      label={t("sugar1.value")}
      value={Math.round(v * 100)}
      min={0}
      max={100}
      step={1}
      renderValue={(value) => `${value}%`}
      disabled={disabled}
      bottomSeparator="none"
      onChange={(next) => onChange({ ...hsv, v: next / 100 })}
    />
  </>;
}
