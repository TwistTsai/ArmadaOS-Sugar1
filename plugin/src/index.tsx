import {Wheel,toHSV,toRGB,type HSV} from "./Wheel";
import {call,definePlugin} from "@decky/api";
import {PanelSection,PanelSectionRow,ToggleField,Dropdown,Field,DialogButton} from "@decky/ui";
import {useEffect,useState,useRef,useSyncExternalStore} from "react";
type Light={on:boolean;mode:number;level:number;color:number[]};
type Lighting=Light & {saved:boolean;available:boolean};
const modes=["自定义常亮","怪兽初醒","流光溢彩","落日余晖","七彩霓虹","如梦似幻","赛博朋克","五彩斑斓","绮丽极光","冬日暖阳","OXP 经典"].map((label,i)=>({label,data:String(i-1)}));
const levels=[1,2,3,4].map(n=>({label:n+" 档",data:String(n)}));

// Decky may remount the panel while the Steam context menu is open.
type Draft={mode?:number;level?:number;hsv?:HSV};
let draft:Draft={};
const listeners=new Set<()=>void>();
function subscribe(fn:()=>void){listeners.add(fn);return ()=>{listeners.delete(fn)}}
function edit(patch:Draft){
 draft={...draft,...patch};
 listeners.forEach(fn=>fn());
}
const controlled={controlled:true};
function Rings({rgb,busy,apply}:{rgb:Lighting;busy:boolean;apply:(cfg:Light)=>Promise<boolean>}){
 const current=useSyncExternalStore(subscribe,()=>draft);
 const mode=current.mode??rgb.mode, level=current.level??rgb.level;
 const hsv=current.hsv??toHSV(rgb.color);
 const color=toRGB(hsv);
 const hex="#"+color.map(v=>v.toString(16).padStart(2,"0")).join("").toUpperCase();
 const disabled=busy||!rgb.available;
 function select(patch:Draft){
   edit(patch);
   if(rgb.on)void apply({on:true,mode:draft.mode??rgb.mode,level:draft.level??rgb.level,color:rgb.color});
 }
 function send(on:boolean){
   return apply(on?{on,mode,level,color}:{on,mode:rgb.mode,level:rgb.level,color:rgb.color});
 }
 const info=!rgb.available?"等待手柄连接":rgb.saved?"开灯时灯效和亮度即时生效，调色后请点应用。手柄不回传实际状态":"尚未写入，当前灯光状态未知";
 return <PanelSection title="手柄灯光">
  <PanelSectionRow><ToggleField label="摇杆灯环" description={info} checked={rgb.on} disabled={disabled} onChange={send}/></PanelSectionRow>
  <PanelSectionRow><Field label="灯效" childrenLayout="below"><Dropdown {...controlled} disabled={disabled} rgOptions={modes} selectedOption={String(mode)} onChange={v=>select({mode:Number(v.data)})}/></Field></PanelSectionRow>
  <PanelSectionRow><Field label="亮度"><Dropdown {...controlled} disabled={disabled} rgOptions={levels} selectedOption={String(level)} onChange={v=>select({level:Number(v.data)})}/></Field></PanelSectionRow>
  {mode===-1&&<>
    <PanelSectionRow><Field label="颜色预览"><span style={{display:"inline-flex",alignItems:"center",gap:8}}><span style={{background:hex,width:32,height:18,border:"1px solid #ffffff80",borderRadius:4}}/>{hex}</span></Field></PanelSectionRow>
    <Wheel hsv={hsv} disabled={disabled} change={hsv=>edit({hsv})}/>
  </>}
  <PanelSectionRow><div style={{width:"100%",display:"flex",justifyContent:"center"}}>
   <DialogButton style={{width:"90%",minWidth:0,textAlign:"center",justifyContent:"center"}} disabled={disabled} onClick={()=>send(true)}>{rgb.on?"应用灯光设置":"应用并开启灯光"}</DialogButton>
  </div></PanelSectionRow>
  {!rgb.on&&<PanelSectionRow><DialogButton style={{display:"block",width:"90%",margin:"0 auto",textAlign:"center"}} disabled={disabled} onClick={()=>send(false)}>发送关灯指令</DialogButton></PanelSectionRow>}
 </PanelSection>
}

type State={rgb:Lighting;warning:string;enabled:boolean;ready:boolean;side:string;rpm:string;temp:string;pwm:string;curve:string;profile:string};
const curves=[{data:"relaxed",label:"静音"},{data:"moderate",label:"均衡"},{data:"aggressive",label:"强冷"}];
function Controls(){
 const [s,set]=useState<State>(),[error,err]=useState(""),[busy,work]=useState(false);
 const sequence=useRef(0);
 useEffect(()=>{
   if(busy)return;
   let active=true;
   async function read(){
     const id=++sequence.current;
     try{const state=await call<[],State>("status");if(active&&id===sequence.current)set(state)}
     catch(e){if(active&&id===sequence.current)err(String(e))}
   }
   read();const id=setInterval(read,3000);
   return ()=>{active=false;clearInterval(id)}
 },[busy]);
 async function change(key:string,value:string|Light){
   ++sequence.current; work(true);err("");
   try{set(await call<[string,string|Light],State>("change",key,value));return true}
   catch(e){err(String(e));return false}finally{work(false)}
 }
 return <><PanelSection title="双屏显示">
 <PanelSectionRow><ToggleField label="小屏 Plasma 桌面" description={s?.ready?"展开自动开启，折叠自动关闭。手动设置保留至下次折叠、展开或重新进入游戏模式。":"等待 Gamescope 分配小屏"} disabled={busy||!s||(!s.ready&&!s.enabled)} checked={!!s?.enabled} onChange={v=>change("screen",v?"on":"off")}/></PanelSectionRow>
 <PanelSectionRow><Field label="跟随手柄方向">{s?.side}</Field></PanelSectionRow>
 </PanelSection>
 {s?.rgb&&<Rings rgb={s.rgb} busy={busy} apply={cfg=>change("rgb",cfg)}/>}
 {error&&<PanelSection><PanelSectionRow><div style={{color:"#ffb490"}}>{error}</div></PanelSectionRow></PanelSection>}
 <PanelSection title="风扇策略">
 <PanelSectionRow><Field label={s?.profile||"读取中"}>{s?.temp} °C · {s?.rpm} RPM · PWM {s?.pwm}</Field></PanelSectionRow>
 <PanelSectionRow><Field label="当前性能档的温控曲线" description="静音 51 · 均衡 72 · 强冷 96，随温度自动提速" childrenLayout="below"><Dropdown disabled={busy||!s||!!s.warning} rgOptions={curves} selectedOption={s?.curve} onChange={v=>change("fan",v.data)}/></Field></PanelSectionRow>
 {s?.warning&&<PanelSectionRow><div style={{color:"#ffb490"}}>{s.warning}</div></PanelSectionRow>}
 </PanelSection></>
}
export default definePlugin(()=>({name:"Sugar Control",titleView:<div>Sugar Control</div>,content:<Controls/>,icon:<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><rect x="2" y="2" width="20" height="11" rx="2"/><rect x="6" y="16" width="12" height="6" rx="1"/></svg>}));
