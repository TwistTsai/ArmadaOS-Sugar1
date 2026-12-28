import type {PointerEvent} from "react";
import {PanelSectionRow,SliderField} from "@decky/ui";

export type HSV={h:number;s:number;v:number};
export function toHSV(rgb:number[]):HSV {
 const [r,g,b]=rgb.map(c=>c/255), v=Math.max(r,g,b), d=v-Math.min(r,g,b);
 const sector=!d?0:v===r?(g-b)/d:v===g?2+(b-r)/d:4+(r-g)/d;
 return {h:(sector*60+360)%360,s:v?d/v:0,v};
}
export function toRGB({h,s,v}:HSV){
 return [5,3,1].map(offset=>{
   const k=(offset+h/60)%6;
   return Math.round(255*v*(1-s*Math.max(0,Math.min(k,4-k,1))));
 });
}
export function Wheel({hsv,disabled,change}:{hsv:HSV;disabled:boolean;change:(value:HSV)=>void}){
 const {h,s,v}=hsv, theta=h*Math.PI/180;
 function pick(e:PointerEvent<HTMLDivElement>){
   if(disabled||!e.isPrimary)return;
   const el=e.currentTarget;
   if(e.type==="pointerdown") el.setPointerCapture(e.pointerId);
   else if(!el.hasPointerCapture(e.pointerId)) return;
   const rect=el.getBoundingClientRect();
   const x=2*(e.clientX-rect.left)/rect.width-1, y=2*(e.clientY-rect.top)/rect.height-1;
   const radius=Math.hypot(x,y);
   change({h:radius<.02?h:(Math.atan2(x,-y)*180/Math.PI+360)%360,s:radius<.02?0:Math.min(1,radius),v});
 }
 return <>
  <PanelSectionRow>
   <div style={{display:"flex",justifyContent:"center",padding:"12px 0",width:"100%"}}>
    <div aria-label="圆形色盘" onPointerDown={pick} onPointerMove={pick}
      style={{width:"min(176px, 85%)",aspectRatio:"1",borderRadius:"50%",position:"relative",
       touchAction:"none",userSelect:"none",cursor:"crosshair",opacity:disabled ? 0.5 : 1,
       background:"radial-gradient(circle closest-side, white, transparent), conic-gradient(red,yellow,lime,cyan,blue,magenta,red)"}}>
      <div style={{position:"absolute",inset:0,borderRadius:"50%",background:"black",opacity:1-v,pointerEvents:"none"}}/>
      <div style={{position:"absolute",pointerEvents:"none",width:13,height:13,border:"2px solid white",
       boxShadow:"0 0 0 1px #0009, inset 0 0 0 1px #0009",borderRadius:"50%",transform:"translate(-50%,-50%)",
       left:(50+50*s*Math.sin(theta))+"%",top:(50-50*s*Math.cos(theta))+"%"}}/>
    </div>
   </div>
  </PanelSectionRow>
  <PanelSectionRow><SliderField label="色相" min={0} max={359} step={1} value={Math.round(h)%360} disabled={disabled} showValue valueSuffix="°" onChange={h=>change({...hsv,h})}/></PanelSectionRow>
  <PanelSectionRow><SliderField label="饱和度" min={0} max={100} step={1} value={Math.round(s*100)} disabled={disabled} showValue valueSuffix="%" onChange={n=>change({...hsv,s:n/100})}/></PanelSectionRow>
  <PanelSectionRow><SliderField label="明度" min={0} max={100} step={1} value={Math.round(v*100)} disabled={disabled} showValue valueSuffix="%" onChange={n=>change({...hsv,v:n/100})}/></PanelSectionRow>
 </>;
}
