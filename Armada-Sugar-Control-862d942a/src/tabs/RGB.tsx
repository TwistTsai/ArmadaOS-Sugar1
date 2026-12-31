import { PanelSection } from "@decky/ui";
import { RgbLighting } from "../components/RgbLighting";
import { Sugar1Rgb } from "../components/Sugar1Rgb";
import { LoadingState } from "../components/LoadingState";
import { ButtonRow, SupportingText } from "../components/widgets";
import type { BackendState } from "../hooks/useBackendState";
import { t } from "../i18n";
import type { RgbConfig, Sugar1Status } from "../types";

export function RGB({ state, sugar1, sugar1Supported }: {
  state: BackendState<RgbConfig | null>;
  sugar1?: BackendState<Sugar1Status>;
  sugar1Supported?: boolean;
}) {
  if (sugar1Supported) return <Sugar1Rgb status={sugar1} />;
  if (state.loading) return <LoadingState label={t("common.loadingSettings")} />;
  if (state.error || !state.value) return <PanelSection>
    <SupportingText className="armada-note-error">{t("rgb.loadError")}: {state.error}</SupportingText>
    <ButtonRow layout="below" onClick={() => { void state.refresh(); }}>{t("common.retry")}</ButtonRow>
  </PanelSection>;
  return <RgbLighting config={state.value} setConfig={state.setValue} />;
}
