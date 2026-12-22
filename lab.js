(()=>{
const svg=document.querySelector('#spectra'),angle=document.querySelector('#angle');
const path=(d,color,width=1,fill="none")=>`<path d="${d}" stroke="${color}" stroke-width="${width}" fill="${fill}" stroke-linejoin="round"/>`;
const text=(x,y,s,size=16)=>`<text x="${x}" y="${y}" font-size="${size}" text-anchor="middle" fill="#435972">${s}</text>`;
const seq=(n,f)=>Array.from({length:n},(_,i)=>f(i)).join("");
function draw(){
 const a=angle.value*Math.PI/180,c=Math.cos(a),s=Math.sin(a);
 const pos=(x,z,h=0)=>[335+510*(x-.5)*c+296*(z-.5)*s,315+138*(x-.5)*s-158*(z-.5)*c-h];
 const axis="#9ab2cb",grid="#d5e2ef";
 let out="";
 for(let i=0;i<=4;i++){
  const x=i/4,[u,v]=pos(x,0);
  out+=path("M"+pos(x,0)+"L"+pos(x,1),grid)+text(u-5,v+23,400+i*75);
  out+=path("M"+pos(0,x)+"L"+pos(1,x),grid);
  const [r,t]=pos(1,x);
  if(i)out+=text(r+22,t+5,"S"+(2*i+1),15);
 }
 const [u,v]=pos(.5,0);
 out+=text(u,v+56,isEnglish?"Wavelength (nm)":"波长 (nm)",18);
 out+=path("M"+pos(0,0,232)+"L"+pos(0,0)+"L"+pos(1,0)+"L"+pos(1,1),axis,1.6);
 const [l,b]=pos(0,0);
 out+=`<g transform="translate(${l-23} ${b-116}) rotate(-90)">${text(0,0,isEnglish?"Intensity (a.u.)":"强度 (a.u.)",17)}</g>`;
 for(let i=8;i>=0;i--){
  const z=i/8,color=`hsl(${221-48*z} 80% ${45-9*z}%)`;
  const d="M"+pos(0,z)+seq(321,k=>{
   const x=k/320,g=(m,w)=>Math.exp(-(((x-m)/w)**2));
   const h=7+54*g(.18+.03*z,.045)+(122+93*z)*g(.39+.16*z,.055+.019*z)+(86-37*z)*g(.70,.047)+27*g(.82,.025)+1.4*Math.sin(k*1.21+i)+1.2*Math.cos(k*2.21);
   return "L"+pos(x,z,h).map(n=>n.toFixed(1));
  })+"L"+pos(1,z);
  out+=`<g fill-opacity=".89">${path(d,"none",0,"#fafcff")}</g><g fill-opacity=".19">${path(d,color,2.1,color)}</g>`;
 }
 svg.innerHTML=out;
 angle.setAttribute("aria-valuetext",angle.value+(isEnglish?" degrees":" 度"));
}
angle.oninput=draw;
document.querySelector('#reset').onclick=()=>{angle.value=32;draw()};
let start,origin;
svg.onpointerdown=e=>{svg.setPointerCapture(e.pointerId);start=e.clientX;origin=+angle.value};
svg.onpointermove=e=>{if(svg.hasPointerCapture(e.pointerId)){angle.value=origin+(e.clientX-start)*74/svg.clientWidth;draw()}};
draw();
const steps=isEnglish ? {
 line:["Select two samples","Specify the time column and the response columns for samples A and B.","Plot both time series","Plot both lines on the same axes and label each sample in the legend."],
 bar:["Group by condition","Select the experimental conditions and mean responses for both samples.","Compare the samples","Group the columns by condition to compare the mean responses of A and B side by side."]
} : {
 line:["选择两组样本","指定时间列和样本 A、B 的响应列。","绘制时间序列","在同一坐标系中绘制两组折线，用图例区分样本。"],
 bar:["指定分组条件","选择实验条件和两组样本的平均响应。","绘制分组柱形图","按实验条件排列柱形，比较同一条件下两组样本的平均响应。"]
};
const nodes=[...document.querySelectorAll(".flow h3,.flow p")].slice(0,4);
steps.fit=nodes.map(n=>n.textContent);
document.querySelectorAll("[data-example]").forEach(btn=>btn.addEventListener("click",()=>{
 nodes.forEach((n,i)=>n.textContent=steps[btn.dataset.example][i]);
}));
const blue="#175ac6",teal="#00877f";
const trace=path("M35 125 L35 18 M35 125 H391","#a7bfd7",1.4)+path("M35 122 C98 122 98 101 124 100 S151 122 178 117 C219 110 208 16 246 16 S278 114 315 114 S350 82 390 94",blue,3);
const drawings=[
 seq(8,i=>path("M"+(46+i*47)+" 6 v132","#c7d9ea"))+seq(5,j=>path("M46 "+(6+j*33)+" h329","#c7d9ea"))+seq(28,i=>`<rect x="${52+i%7*47}" y="${12+Math.floor(i/7)*33}" width="35" height="21" rx="3" fill="${i%7<2?blue:teal}" opacity="${.13+.68*Math.sin(i*3.75)**2}"/>`),
 trace+path("M246 16V125 M124 100V125",teal,1.5)+seq(2,i=>`<circle cx="${i?124:246}" cy="${i?100:16}" r="5" fill="${teal}"/>`),
 seq(14,i=>`<ellipse cx="${163+6*i}" cy="72" rx="${140-9*i}" ry="${64-4.5*i}" transform="rotate(-8 210 72)" stroke="hsl(${221-i*3} 78% 42%)" stroke-width="1.6" fill="none"/>`),
 `<rect x="102" y="6" width="216" height="132" fill="white" stroke="#afc6df"/><g transform="translate(110 11) scale(.47 .68)">${trace}</g>`+seq(3,i=>text(147+i*65,120,["OPJU","PNG","SVG"][i],14))
];
document.querySelectorAll(".feature-list article").forEach((card,i)=>card.insertAdjacentHTML("beforeend",`<svg aria-hidden="true" viewBox="0 0 420 150">${drawings[i]}</svg>`));
})();
