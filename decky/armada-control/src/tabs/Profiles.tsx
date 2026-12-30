import { Sugar1Hardware } from "../components/Sugar1Hardware";
import { showArmadaModal } from "../components/modalFocusView";
import { Field, PanelSection } from "@decky/ui";
import { useRef } from "react";
import type { Dispatch, SetStateAction } from "react";
import { CreateCurveModal } from "../components/CreateCurveModal";
import { FanCurveEditorModal } from "../components/FanCurveEditorModal";
import { LoadingState } from "../components/LoadingState";
import { ButtonRow, ReadOnlyRow, SectionDescription, SupportingText } from "../components/widgets";
import type { BackendState } from "../hooks/useBackendState";
import { t, translateLabel } from "../i18n";
import { titleCase } from "../lib/util";
import { markConfigFieldChange } from "../lib/configMutation";
import type { Config, CurvesState, FanCurve, ProfilesConfig, Sugar1Status } from "../types";
import { PowerProfileEditorModal } from "./Power";

export function Profiles({ config, setConfig, state, sugar1, sugar1Supported }: {
  config: Config & ProfilesConfig;
  setConfig: Dispatch<SetStateAction<Config | null>>;
  state: BackendState<CurvesState>;
  sugar1?: BackendState<Sugar1Status>;
  sugar1Supported?: boolean;
}) {
  const { value: curves, setValue: setCurves, error, refresh, loading } = state;
  const latestConfig = useRef(config);
  latestConfig.current = config;
  const sugar1Status = sugar1Supported ? sugar1?.value ?? null : null;

  const fanSaved = (next: CurvesState) => {
    markConfigFieldChange(setConfig, "power");
    setCurves(next);
    setConfig((current) => current?.power ? { ...current, power: { ...current.power, fan_curves: next.fanCurves } } : current);
  };
  const editFan = (id: string, createdCurve?: FanCurve) => {
    if (!curves) return;
    showArmadaModal(<FanCurveEditorModal initial={curves} curveId={id} createdCurve={createdCurve} onSaved={fanSaved} />);
  };
  const createFan = () => {
    if (!curves) return;
    showArmadaModal(<CreateCurveModal
      initial={curves}
      initialBaseCurve={curves.profiles[curves.activeProfile]?.fan_curve || ""}
      onCreated={editFan}
    />);
  };
  const editPower = (profileId: string) => showArmadaModal(<PowerProfileEditorModal
    profileId={profileId}
    getLatestConfig={() => latestConfig.current}
    setConfig={setConfig}
    onSaved={(next) => setCurves((current) => current ? {
      ...current,
      profiles: { ...current.profiles, [profileId]: next.power.profiles[profileId] },
    } : current)}
  />);

  const profiles = Object.entries(config.power.profiles);
  if (loading || (!curves && !error)) return <LoadingState label={t("common.loadingSettings")} />;

  return <div>
    {sugar1Supported && <Sugar1Hardware />}
    <PanelSection title={t("profiles.performance")}>
      <SectionDescription>{t("profiles.performanceDescription")}</SectionDescription>
      {profiles.map(([id, profile], index) => <ButtonRow key={id} bottomSeparator={index === profiles.length - 1 ? "none" : "standard"} layout="below" onClick={() => editPower(id)}>
        {translateLabel(profile.label || titleCase(id))}
      </ButtonRow>)}
    </PanelSection>
    <PanelSection title={t("profiles.fans")}>
      <SectionDescription>{t("profiles.fansDescription")}</SectionDescription>
      {sugar1Supported && sugar1Status ? <>
        <ReadOnlyRow
          label={t("profiles.fanStatus")}
          description={[sugar1Status.profile, sugar1Status.curve, `${sugar1Status.rpm} RPM`, `PWM ${sugar1Status.pwm}`].filter(Boolean).join(" · ")}
        />
        {sugar1Status.warning ? <SupportingText className="armada-note-error">{sugar1Status.warning}</SupportingText> : null}
      </> : null}
      {sugar1Supported && !sugar1Status && sugar1?.error ? <SupportingText className="armada-note-error">{sugar1.error}</SupportingText> : null}
      {error ? <>
        <Field label={t("profiles.loadingError")} description={error} bottomSeparator="none" />
        <ButtonRow layout="below" onClick={() => { void refresh(); }}>{t("common.retry")}</ButtonRow>
      </> : null}
      {curves ? <>
        {Object.entries(curves.fanCurves).map(([id, curve]) => <ButtonRow key={id} layout="below" onClick={() => editFan(id)}>
          {translateLabel(curve.label || titleCase(id))}
        </ButtonRow>)}
        <ButtonRow variant="primary" bottomSeparator="none" layout="below" disabled={!Object.keys(curves.fanCurves).length} onClick={createFan}>{t("fanCurve.add")}</ButtonRow>
      </> : null}
    </PanelSection>
  </div>;
}
