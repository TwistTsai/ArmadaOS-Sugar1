import {call,definePlugin} from "@decky/api";
import {PanelSection,PanelSectionRow,ToggleField,Dropdown,Field} from "@decky/ui";
import {useEffect,useState} from "react";
type State={warning:string;enabled:boolean;ready:boolean;side:string;rpm:string;temp:string;pwm:string;curve:string;profile:string};
const curves=[{data:"relaxed",label:"静音"},{data:"moderate",label:"均衡"},{data:"aggressive",label:"强冷"}];
function Controls(){
 const [s,set]=useState<State>(),[error,err]=useState(""),[busy,work]=useState(false);
 async function read(){try{set(await call<[],State>("status"))}catch(e){err(String(e))}}
 useEffect(()=>{if(busy)return; read();const id=setInterval(read,3000);return ()=>clearInterval(id)},[busy]);
 async function change(key:string,value:string){work(true);err("");try{set(await call<[string,string],State>("change",key,value))}catch(e){err(String(e))}finally{work(false)}}
 return <><PanelSection title="双屏显示">
 <PanelSectionRow><ToggleField label="小屏 Plasma 桌面" description={s?.ready?"仅本次游戏会话生效，重启默认关闭":"等待 Gamescope 分配小屏"} disabled={busy||!s||(!s.ready&&!s.enabled)} checked={!!s?.enabled} onChange={v=>change("screen",v?"on":"off")}/></PanelSectionRow>
 <PanelSectionRow><Field label="跟随手柄方向">{s?.side}</Field></PanelSectionRow>
 </PanelSection>
 <PanelSection title="风扇策略">
 <PanelSectionRow><Field label={s?.profile||"读取中"}>{s?.temp} °C · {s?.rpm} RPM · PWM {s?.pwm}</Field></PanelSectionRow>
 <PanelSectionRow><Field label="当前性能档的温控曲线" description="静音 51 · 均衡 72 · 强冷 96，随温度自动提速" childrenLayout="below"><Dropdown disabled={busy||!s||!!s.warning} rgOptions={curves} selectedOption={s?.curve} onChange={v=>change("fan",v.data)}/></Field></PanelSectionRow>
 {(error||s?.warning)&&<PanelSectionRow><div style={{color:"#ffb490"}}>{error||s?.warning}</div></PanelSectionRow>}
 </PanelSection></>
}
export default definePlugin(()=>({name:"Sugar Control",titleView:<div>Sugar Control</div>,content:<Controls/>,icon:<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><rect x="2" y="2" width="20" height="11" rx="2"/><rect x="6" y="16" width="12" height="6" rx="1"/></svg>}));
