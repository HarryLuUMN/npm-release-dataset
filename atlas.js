'use strict';
const $ = s => document.querySelector(s);
const fmt = n => n == null ? '—' : n.toLocaleString('en-US');
const month = s => new Date(s+'-01T00:00:00Z').toLocaleDateString('en-US',{month:'short',year:'numeric',timeZone:'UTC'});
const statusText = {estimated:'Estimated',observed:'Monthly list',survivors:'Archive',partial_start:'Partial archive',late_boundary:'Late cutoff',missing_boundary:'Missing cutoff',provisional:'Provisional'};
const metrics = {
  total:['Cumulative names','Distinct names observed since November 2010, including those later removed.'],
  new_packages:['New packages','Names observed for the first time this month. Each name counts once.'],
  scoped:['Scoped packages','New names with a scope, such as @types/node.'],
  unscoped:['Unscoped packages','New names published without a scope, such as express.'],
  share:['Scoped share','Percentage of new names that begin with @.'],
  closing:['Listed packages','Distinct names on the closing list. This series starts in May 2022.']
};
let data, rows, metric='total', range=0, index, pointerX;
const value = (n,k) => n != null && k==='share' ? n.toFixed(1)+'%' : fmt(n);
const partial = r => ['partial_start','provisional'].includes(r.status);

async function csv(file){
  const response = await fetch(file+'.csv');
  if (!response.ok) throw Error(file);
  const [head,...lines]=(await response.text()).trim().split(/\r?\n/);
  const columns=head.split(',');
  return lines.map(line=>Object.fromEntries(line.split(',').map((v,i)=>
    [columns[i],v==='' ? null : /^\d+$/.test(v) ? Number(v) : v])));
}

async function init(){
  const [monthly,intervals,pins]=await Promise.all([csv('data/new_packages_monthly'),csv('data/intervals'),csv('pipeline/snapshots')]);
  const totals={new_packages:0,scoped:0,unscoped:0};
  // The monthly split already includes the combined count. Use the interval for inventory only.
  const byEnd=new Map(intervals.map(r=>[r.end,r]));
  data=monthly.map((r,i)=>{
    const interval=byEnd.get(monthly[i+1]?.month ?? intervals.at(-1).end);
    const closed=interval!=null || r.new_packages!=null;
    const delta=r.new_packages==null ? interval||r : r;
    for(const k in totals) totals[k]+=delta[k]??0;
    const missing=!closed;
    return {...r, total:missing?null:totals.new_packages,
      totalScoped:missing?null:totals.scoped,totalUnscoped:missing?null:totals.unscoped,
      share:r.new_packages ? 100*r.scoped/r.new_packages:null,
      closing:missing?null:interval?.closing??null};
  });
  const last=data.at(-1), closed=partial(last)?data.at(-2):last;
  const peak=data.reduce((a,b)=>a.new_packages>b.new_packages?a:b);
  const date=new Date(pins.at(-1).published_utc).toLocaleDateString('en-US',{day:'numeric',month:'long',year:'numeric',timeZone:'UTC'});
  $('#notes').innerHTML='<p><b>'+month(closed.month)+' · Latest closed month</b>'+fmt(closed.new_packages)+' new names appeared. Scoped packages made up '+value(closed.share,'share')+' of them.</p>'+
    '<p><b>'+month(peak.month)+' · Largest monthly count</b>Of '+fmt(peak.new_packages)+' new names, '+fmt(peak.unscoped)+' were unscoped. Bulk publishing can produce sharp spikes.</p>'+
    '<p><b>'+date+' · Latest snapshot</b>'+fmt(last.closing)+' names were listed. '+(partial(last)?'The final observation is provisional.':'')+'</p>';
  for(const y of new Set(data.map(r=>r.month.slice(0,4)).reverse())) $('#year').add(new Option(y,y));
  $('#year').onchange=table;
  table();
  $('#loading').hidden=true;
  $('#content').hidden=false;
  $('#reset').onclick=()=>select('total');
  for(const button of document.querySelectorAll('#ranges button')){
    button.onclick=()=>{range=Number(button.dataset.n);render()};
  }
  $('#plot').onpointermove=point;
  $('#plot').onpointerdown=point;
  $('#plot').onpointerleave=e=>{if(e.pointerType==='mouse') inspect(rows.length-1,false)};
  $('#plot').onkeydown=e=>{
    if(!['ArrowLeft','ArrowRight','Escape','Home','End'].includes(e.key))return;
    e.preventDefault();
    inspect(e.key==='Home'?0:e.key==='ArrowLeft'?index-1:e.key==='ArrowRight'?index+1:rows.length-1,e.key!=='Escape');
  };
  render();
  window.addEventListener('resize',render);
}
function table(){
  const note=$('#coverage');
  note.hidden=$('#year').value!=='2025';
  note.innerHTML='May and June are <b>estimates</b> based on package creation dates. Their combined count of <b>102,019</b> was measured directly. <a href="data/new_packages_observed.csv" download>Original CSV ↓</a>';
  $('tbody').innerHTML=data.filter(r=>r.month.startsWith($('#year').value)).reverse().map(r=>
    '<tr>'+[month(r.month),fmt(r.new_packages),fmt(r.scoped),fmt(r.unscoped),value(r.share,'share'),statusText[r.status]]
    .map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('');
}
function select(key){
  metric=key;
  render();
  $('#history').scrollIntoView({block:'start'});
}
function render(){
  rows=data.slice(-range);
  for(const b of document.querySelectorAll('#ranges button'))b.setAttribute('aria-pressed',Number(b.dataset.n)===range);
  $('#title').textContent=metrics[metric][0];
  $('#definition').textContent=metrics[metric][1];
  $('#reset').hidden=metric==='total';
  const cards=$('#highlights');
  cards.replaceChildren();
  for(const k of Object.keys(metrics).slice(1)){
    const b=document.createElement('button');
    b.className='mini';
    b.title='Show '+metrics[k][0].toLowerCase()+' in the main chart';
    b.setAttribute('aria-pressed',metric===k);
    const end=rows.at(-1);
    b.innerHTML='<span class="label">'+metrics[k][0]+'</span><div class="spark"></div><small>'+month(end.month)+' · '+value(end[k],k)+(partial(end)?' · partial':'')+'</small>';
    b.onclick=()=>select(k);
    cards.append(b);
    chart(b.querySelector('.spark'),k,true);
  }
  chart($('#plot'),metric,false);
  inspect(rows.length-1,false);
}
function point(e){
  const local=e.clientX-$('#plot').getBoundingClientRect().left;
  inspect(Math.round((local-pointerX.left)/pointerX.pitch),true);
}
function inspect(i,active){
  index=Math.min(rows.length-1,Math.max(0,i));
  const r=rows[index];
  const combined=r.status==='estimated' && (metric==='total'||metric==='closing') && r.month==='2025-06';
  const label=combined?'July 1 check':metric==='closing'&&r.closing==null?'No list':statusText[r.status];
  $('#period').textContent=month(r.month)+' · '+label;
  $('#definition').textContent=r.status==='estimated'
    ? 'May and June added 102,019 names together. Creation dates estimate the split because the June 1 list is missing.'
    : metrics[metric][1];
  $('#value').textContent=value(r[metric],metric);
  const cumulative=metric==='total';
  const parts=cumulative ? ['totalScoped','totalUnscoped']:['scoped','unscoped'];
  $('#split').innerHTML=parts.map((p,j)=>'<div class="stat"><span><i style="color:'+(j?'#999;border-top-style:dashed':'#555')+'"></i>'+(j?'Unscoped':'Scoped')+'</span>'+fmt(r[p])+'</div>').join('');
  $('#split').hidden=!['total','new_packages'].includes(metric);
  const x=pointerX.left+pointerX.pitch*index;
  $('#cursor').innerHTML=active ? '<line x1="'+x+'" x2="'+x+'" y1="10" y2="'+pointerX.bottom+'" stroke="#888"/>'+
    (r[metric]!=null?dot(x,pointerX.y(r[metric]),4,'#111'):'') : '';
}
function dot(x,y,r,fill){
  return '<circle cx="'+x+'" cy="'+y+'" r="'+r+'" stroke="#111" stroke-width="1.4" fill="'+fill+'"/>';
}
function chart(el,key,small){
  const series=key==='closing'?rows.filter(r=>r.method!=='creation'):rows;
  const w=el.clientWidth,h=el.clientHeight,L=small?34:43,R=w-(small?10:22),B=h-24,T=13;
  const max=Math.max(...series.map(r=>r[key]));
  const ticks=small?2:key==='total'?7:4;
  const step=10**Math.floor(Math.log10(max/ticks||1));
  const top=key==='share'?100:key==='total'?Math.ceil(max/1e6)*1e6:Math.ceil(max/ticks/step)*step*ticks;
  const pitch=(R-L)/(series.length-1);
  const x=i=>L+i*pitch, y=v=>B-(B-T)*v/top;
  const label=n=>key==='share'?n+'%':n>=1e6?+(n/1e6).toFixed(2)+'M':n>=1000?n/1000+'k':n;
  let html='';
  function line(a,b,c,d,color,dash=''){
    return '<line x1="'+a+'" y1="'+b+'" x2="'+c+'" y2="'+d+'" stroke="'+color+'" stroke-dasharray="'+dash+'"/>';
  }
  function text(a,b,str,anchor){
    return '<text x="'+a+'" y="'+b+'" text-anchor="'+anchor+'">'+str+'</text>';
  }
  for(let i=0;i<=ticks;i++){
    const v=top*i/ticks;
    html+=line(L,y(v),R,y(v),i?'#ccc':'#999',i?'3 4':'')+text(L-6,y(v)+4,label(v),'end');
  }
  const count=small?2:Math.max(3,Math.floor((R-L)/85));
  for(let i=0;i<count;i++){
    const j=Math.round(i*(series.length-1)/(count-1));
    const date=series[j].month;
    const str=small||series.length>100?date.slice(0,4):month(date).replace(' 20',' ’');
    html+=text(x(j),h-4,str,i===0?'start':i===count-1?'end':'middle');
  }
  const launch=series.findIndex(r=>r.month==='2022-11');
  if(launch>=0)html+=line(x(launch),T,x(launch),B,'#666','4 4');
  const keys=small?[key]:key==='total'?['totalUnscoped','totalScoped',key]:key==='new_packages'?['unscoped','scoped',key]:[key];
  for(const k of keys){
    let path='',prev=-1;
    series.forEach((r,i)=>{
      if(r[k]==null)return;
      if(prev>=0&&i!==prev+1) html+=line(x(prev),y(series[prev][k]),x(i),y(r[k]),'#666','2 3');
      path+=(prev<0||prev+1!==i?'M':'L')+x(i)+','+y(r[k]);
      prev=i;
    });
    if(small){
      const id='shade-'+key;
      const area=path.split('M').slice(1).map(segment=>{
        const points=segment.split('L');
        return 'M'+segment+'L'+points.at(-1).split(',')[0]+','+B+'L'+points[0].split(',')[0]+','+B+'Z';
      }).join('');
      html+='<defs><pattern id="'+id+'" width="5" height="5" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".72" fill="#888"/></pattern></defs><path d="'+area+'" fill="url(#'+id+')"/>';
    }
    const main=k===key,dashed=k.toLowerCase().includes('unscoped')&&!main;
    html+='<path d="'+path+'" fill="none" stroke="'+(main?'#090909':dashed?'#999':'#555')+'" stroke-width="'+(main?small?1.8:3.4:1.5)+'" stroke-linejoin="round" stroke-dasharray="'+(dashed?'5 3':'')+'"/>';
    if(main)series.forEach((r,i)=>{
      const estimated=r.status==='estimated' && key!=='closing' && !(key==='total'&&r.month==='2025-06');
      if(estimated && r[k]!=null){
        const size=small?3:5;
        html+='<path transform="translate('+x(i)+' '+y(r[k])+')" d="M0 -'+size+'L'+size+' 0L0 '+size+'L-'+size+' 0Z" fill="white" stroke="black" stroke-width="1.4"/>';
      }
      if(r[k]!=null&&(partial(r)||i===series.length-1||i===series.length-2&&partial(series.at(-1))))
        html+=dot(x(i),y(r[k]),small?2.2:3.7,partial(r)?'white':'black');
    });
  }
  if(!small){
    rows=series;
    pointerX={left:L,pitch,bottom:B,y};
    html+='<g id="cursor"></g>';
  }
  el.innerHTML='<svg aria-hidden="true" width="'+w+'" height="'+h+'">'+html+'</svg>';
}
init().catch(e=>{console.error(e);$('#loading').hidden=false;$('#loading').textContent='Unable to read the dataset. Reload this page or download the CSV above.'});
