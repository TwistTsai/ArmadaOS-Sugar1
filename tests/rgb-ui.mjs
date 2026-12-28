import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
const code=fs.readFileSync("plugin/dist/index.js","utf8").split("export { index as default")[0];
const jsx=(type,props)=>({type,props});
const ctx={
 window:{__DECKY_SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED_deckyLoaderAPIInit:{connect:()=>({_version:2})}},
 SP_JSX:{jsx,jsxs:jsx,Fragment:"Fragment"},
 SP_REACT:{useSyncExternalStore:(_,get)=>get()},
 DFL:new Proxy({},{get:(_,k)=>k})
};
vm.runInNewContext(code,ctx);
const {Rings,Wheel,toRGB,toHSV}=ctx;
for(let r=0;r<=255;r+=17)for(let g=0;g<=255;g+=17)for(let b=0;b<=255;b+=17){
 assert.deepEqual([...toRGB(toHSV([r,g,b]))],[r,g,b]);
}
function find(node,type){
 if(Array.isArray(node))return node.flatMap(n=>find(n,type));
 if(!node?.props)return [];
 return [...(node.type===type?[node.props]:[]),...find(node.props.children,type)];
}
const writes=[];
const rgb={on:true,mode:-1,level:2,color:[248,72,9],available:true,saved:true};
const render=()=>Rings({rgb,busy:false,apply:cfg=>writes.push(cfg)});
const menus=()=>find(render(),"Dropdown");
menus()[0].onChange({data:"0"});
menus()[1].onChange({data:"4"});
assert.deepEqual(menus().map(m=>m.selectedOption),["0","4"]);
assert.ok(menus().every(m=>m.controlled));
assert.equal(writes.at(-1).mode,0);
assert.equal(writes.at(-1).level,4);
rgb.on=false;
menus()[0].onChange({data:"-1"});
menus()[1].onChange({data:"1"});
assert.equal(writes.length,2);
assert.deepEqual(menus().map(m=>m.selectedOption),["-1","1"]);
const wheel=Wheel(find(render(),Wheel)[0]);
const area=find(wheel,"div").find(el=>el.onPointerDown);
const currentTarget={setPointerCapture(){},hasPointerCapture:()=>true,getBoundingClientRect:()=>({left:0,top:0,width:200,height:200})};
for(const [x,y,expected] of [[100,0,[248,0,0]],[100,100,[248,248,248]],[100,200,[0,248,248]]]){
 area.onPointerDown({type:"pointerdown",isPrimary:true,currentTarget,clientX:x,clientY:y});
 const hsv=find(render(),Wheel)[0].hsv;
 assert.deepEqual([...toRGB(hsv)],expected);
}
assert.equal(writes.length,2);
const button=find(render(),"DialogButton")[0];
assert.equal(button.style.textAlign,"center");
button.onClick();
assert.deepEqual([...writes.at(-1).color],[0,248,248]);
assert.equal(writes.at(-1).level,1);
console.log("RGB panel and wheel checks passed");
