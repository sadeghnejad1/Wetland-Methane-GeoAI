'use strict';
const {sites,metrics}=window.wetlandData;
const $=id=>document.getElementById(id);
const names={baseline:'Seasonal median',rf:'Random Forest',xgb:'XGBoost'};
const ticks=s=>Number(s.slice(0,4))*12+Number(s.slice(-2));
let rows,x,column;
for(const s of sites){
  $('site').add(new Option(s.id+' · '+s.name,s.id));
  const b=document.createElement('button');
  b.style.left=(s.lon+180)/3.6+'%';
  b.style.top=(90-s.lat)/1.8+'%';
  b.title=s.name+' · '+s.id;
  b.setAttribute('aria-label',b.title);
  b.onclick=()=>{$('site').value=s.id;render()};
  $('map').append(b);
}
for(const id of ['baseline','xgb','rf']){
  const [score,,lo,hi]=metrics[id];
  const tr=$('results').insertRow();
  for(const v of [names[id],score.toFixed(2),id==='baseline'?'Reference':lo+' to '+hi])
    tr.insertCell().textContent=v;
}
function inspect(i){
  const r=rows[i];
  $('month').value=i;
  $('month').setAttribute('aria-valuetext',r[0]);
  $('cursor').setAttribute('transform','translate('+x(r)+',0)');
  $('details').innerHTML=r[0]+' · '+r[5]+' days &nbsp; <b>'+r[1].toFixed(1)+' tower</b> &nbsp; <em>'+r[column].toFixed(1)+' model</em>';
}
function render(){
  const s=sites.find(t=>t.id===$('site').value);
  rows=s.rows;
  column={baseline:2,rf:3,xgb:4}[$('model').value];
  [...$('map').querySelectorAll('button')].forEach((b,i)=>{
    b.classList.toggle('on',sites[i]===s);
    b.setAttribute('aria-pressed',String(sites[i]===s));
  });
  $('name').textContent=s.name;
  $('station').textContent=s.id;
  $('location').textContent=s.lat.toFixed(3)+'°, '+s.lon.toFixed(3)+'°  ·  '+s.n+' training sites';
  $('month').max=rows.length-1;
  const vals=rows.flatMap(r=>[r[1],r[column]]);
  const a=Math.floor(Math.min(0,...vals)), z=Math.ceil(Math.max(1,...vals));
  const first=ticks(rows[0][0]),last=ticks(rows.at(-1)[0]);
  x=r=>54+458*(ticks(r[0])-first)/(last-first);
  const y=v=>184-164*(v-a)/(z-a);
  let svg='';
  for(let i=0;i<=4;i++){
    const v=a+(z-a)*i/4;
    svg+='<path stroke="#34515b" d="M54 '+y(v)+'h458"/><text x="45" y="'+(y(v)+5)+'" text-anchor="end" fill="#bdd4d5">'+v.toFixed(z-a<10?1:0)+'</text>';
  }
  for(const i of [0,Math.floor(rows.length/2),rows.length-1])
    svg+='<text fill="#bdd4d5" x="'+x(rows[i])+'" y="215" text-anchor="middle">'+rows[i][0]+'</text>';
  for(const c of [1,column]){
    const color=c===1?'#7fe6c3':'#ffbf73';
    const path=rows.map((r,i)=>(i&&ticks(r[0])-ticks(rows[i-1][0])===1?'L':'M')+x(r)+' '+y(r[c])).join(' ');
    svg+='<path fill="none" stroke="'+color+'" stroke-width="2.6" d="'+path+'"/>';
    for(const r of rows)svg+='<circle fill="'+color+'" cx="'+x(r)+'" cy="'+y(r[c])+'" r="2.3"/>';
  }
  $('plot').innerHTML=svg+'<path id="cursor" d="M0 9V188" stroke="#fcfcfc" stroke-dasharray="4 4"/>';
  const errors=rows.map(r=>r[column]-r[1]);
  const avg=v=>(v.reduce((a,b)=>a+b,0)/v.length).toFixed(2);
  $('stats').innerHTML='<div>Months<strong>'+rows.length+'</strong></div><div>Mean abs. error<strong>'+avg(errors.map(Math.abs))+'</strong></div><div>Bias<strong>'+avg(errors)+'</strong></div>';
  inspect(rows.length-1);
}
$('plot').onpointermove=$('plot').onclick=e=>{
  const px=(e.clientX-$('plot').getBoundingClientRect().left)*560/$('plot').getBoundingClientRect().width;
  inspect(rows.reduce((best,r,i)=>Math.abs(x(r)-px)<Math.abs(x(rows[best])-px)?i:best,0));
};
$('month').oninput=e=>inspect(+e.target.value);
$('site').onchange=$('model').onchange=render;
$('site').value='US-Myb';
render();
