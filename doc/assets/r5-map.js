const ic={board:'<rect x="2" y="3" width="20" height="18" rx="3"/><rect x="8" y="8" width="8" height="8" rx="1"/><path d="M10 8V5m4 3V5m-4 11v3m4-3v3M8 10H5m3 4H5m11-4h3m-3 4h3"/>',
 wires:'<rect x="2" y="2" width="8" height="6" rx="1"/><rect x="14" y="16" width="8" height="6" rx="1"/><path d="M6 8v4h12v4m-1-9h4m-2-2v4M3 18h4"/>',
 copy:'<rect x="8" y="8" width="13" height="13" rx="2"/><path d="M15 5V3H3v12h2"/>',
 arrow:'<path d="M3 12h17m-7-7 7 7-7 7"/>'};
function plug(t,size=44){
 let shape='',gold='var(--sc-rx)',ink='var(--sc-ink)';
 if(t==='바나나')shape=[12,32].map((x,i)=>'<circle cx="'+x+'" cy="16" r="9" fill="'+(i?'#24333b':'#c53420')+'" stroke="none"/><circle cx="'+x+'" cy="16" r="4" fill="#16242c" stroke="#c7d2d4"/>').join('');
 else if(/SMA|동축/.test(t))shape='<polygon points="9,16 15,5 29,5 35,16 29,27 15,27" fill="'+gold+'"/><circle cx="22" cy="16" r="9" fill="white"/><circle cx="22" cy="16" r="5.7"/><circle cx="22" cy="16" r="1.65" fill="'+gold+'"/>';
 else if(/RJ45|LAN|UTP/.test(t))shape='<rect x="5" y="3" width="34" height="26" rx="2"/><path d="M9 8h26v12h-6v4H15v-4H9Z" fill="'+ink+'"/>'+arr(8).map(i=>'<path d="M'+(11.5+3*i)+' 8v6" stroke="'+gold+'" stroke-width="1.65"/>').join('');
 else if(/USB/.test(t))shape='<rect x="3" y="7" height="18" width="38" rx="9"/><rect x="6" y="10" height="12" width="32" rx="6" fill="'+ink+'"/><path stroke="'+gold+'" stroke-width="3" d="M10 16h24"/>';
 else if(/나사|DC|전원|바나나/.test(t))shape='<rect x="5" y="5" width="34" height="22" rx="3" fill="var(--sc-accent-soft)"/><path d="M22 5v22"/>'+[13.5,30.5].map(x=>'<circle cx="'+x+'" cy="16" r="5.5"/><path d="M'+(x-4)+' 20l8-8"/>').join('');
 else if(/비접촉|위치|팁/.test(t))shape='<circle cx="22" cy="16" r="9"/><path d="M6 16h11m10 0h11M22 2v10m0 8v10"/>';
 else if(/핀|헤더|XH/.test(t)){let n=/16/.test(t)?8:/4/.test(t)?4:/2/.test(t)?2:6;
 shape='<path d="M2 6h16v3h8V6h16v20H2Z"/>'+arr(n===8?16:n).map(i=>'<circle cx="'+(7+30*(i%n)/(n-1))+'" cy="'+(n===8?13+7*Math.floor(i/n):17)+'" r="'+(n===8?1.35:2.15)+'" fill="'+gold+'"/>').join('')}
 else shape='<rect x="4" y="5" width="36" height="22" rx="4"/><path d="M9 16h7l4-6 5 12 4-6h6"/>';
 return '<svg aria-hidden="true" width="'+size+'" height="'+Math.round(size*.73)+'" viewBox="0 0 44 32" fill="white" stroke="'+ink+'" stroke-width="1.4" stroke-linejoin="round">'+shape+'</svg>';
}
const icons={...ic,guide:'<rect x="5" y="4" width="14" height="18" rx="2"/><rect x="9" y="2" width="6" height="4" rx="1" fill="white"/><path d="M8 11l2 2 5-4m-7 8h8"/>'};
function icon(key){
 return '<svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-linejoin="round" stroke-linecap="round" stroke-width="1.65">'+icons[key]+'</svg>';
}
for(const [id,k] of [['tab0','board'],['tab1','wires'],['tab4','guide']])by(id).insertAdjacentHTML('afterbegin',icon(k));
document.querySelector('[data-copy]').insertAdjacentHTML('afterbegin',icon('copy'));
const arr=n=>Array.from({length:n},(_,i)=>i),esc=html;
function portName(k,p){
 const ref=p.ref;
 if(k==='lisn')return ({J1:'입력 바나나',J2:'입력 단자대',J3:'출력 바나나',J4:'출력 단자대',J5:'RF · SMA',J20:'표시 · JST PH',JP1:'범위 +',JP2:'범위 −',JP3:'점퍼 보관',JP4:'T1 연결',JP5:'개별 선',JP6:'합·차',JP10:'5 µH +',JP11:'50 µH +',JP12:'5 µH −',JP13:'50 µH −',JP14:'개별 선택',JP15:'혼합 선택',JP16:'개별 표시',JP17:'혼합 표시'})[ref];
 if(k.startsWith('isn'))return ({J1:'센서 RJ45',J5:'상대 RJ45',SW1:'경로 선택',J10:'RF · SMA',J20:'표시 · JST PH'})[ref]||p.value;
 if(k==='limiter')return ref==='J1'?'입력 SMA':'출력 SMA';
 if(k==='lpad')return p.value.replace('_',' · ').replace('R',' Ω');
 if(k==='osl')return ['','바나나','OSL SMA','75 Ω','RJ45 공통','실드 점퍼','공통 SMA','150 Ω','49.9 Ω','150 Ω','단락','합성 SMA','A 출력','B 출력'][+ref.slice(1)];
 return ({J1:'P1 SMA',J2:'P2 SMA',J3:'코일 홀'})[ref]||p.value;
}
function connectorPoint(k,ref){
 const pt=field.plan(k).ports[ref];
 if(k==='lisn'&&['J2','J4'].includes(ref))return [pt[0]+(ref==='J2'?2.54:0),pt[1]+(ref==='J4'?2.54:0)];
 if(ref==='J20')return [pt[0]+1,pt[1]];
 return pt;
}
function portPoints(k,ref){
 const pt=connectorPoint(k,ref);
 if(k==='coil'&&ref==='J3')return [[24.175,25.85],[50.825,7.15]];
 if((k==='lisn'&&['J1','J3'].includes(ref))||(k==='osl'&&ref==='J1'))return [[pt[0]-10,pt[1]],[pt[0]+10,pt[1]]];
 return [pt];
}
function markPoint(x,y,r){
 return '<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="#ffb13919" stroke="#fff" stroke-width="5"/><circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="none" stroke="#e6731b" stroke-width="3"/>';
}
function partFocus(key,ref){
 const p=connectorPoint(key,ref),r=portPoints(key,ref).length>1?21:ref==='SW1'||['J1','J5'].includes(ref)&&key.startsWith('isn')?14:9;
 return '<svg class="focus-pic" viewBox="'+[p[0]-r*1.3,p[1]-r*.8,r*2.6,r*1.6].join(' ')+'" aria-hidden="true">'+cadImage(key,0,0,1)+'</svg>';
}
const boardsUI=(()=>{
 const groups=[['전원 · 통신',['01','02-2P','02-4P']],['수신 보호',['05A','05B']],['보정 · 검사',['07','08','09']]];
 const desc=['전원선 잡음 측정','이더넷 2쌍','이더넷 4쌍','LISN 수신 보호','ISN 수신 보호','150 Ω ↔ 50 Ω','개방·단락·부하','공심 코일 검사'];
 const guide={ '01':'lisn','02-2P':'isn','02-4P':'isn','05A':'receive','05B':'receive','07':'lpad','08':'osl','09':'coil'};
 let current='',ref='',key='',angle=false,marks=true,focus=null,magnify=1;
 const list=by('board-list'),zoom=by('board-modal');
 list.innerHTML=groups.map(([name,ids])=>'<div><h4>'+name+'</h4>'+ids.map(id=>{
  const b=SNAP.B[id];
  return '<a href="#b/'+id+'"><span>'+id+'</span>'+desc[boardIDs.indexOf(id)]+'</a>';
 }).join('')+'</div>').join('');
 by('search').oninput=e=>{
  const q=e.target.value.trim().toLowerCase();
  for(const a of list.querySelectorAll('a')){
   const b=SNAP.B[a.hash.split('/')[1]];
   a.hidden=!(a.textContent+' '+b.title+' '+b.code+' '+JSON.stringify(SNAP.P[b.key])+' '+ASSEMBLY[b.key].parts.map(c=>c.mpn).join(' ')).toLowerCase().includes(q);
  }
  for(const group of list.children)group.hidden=!group.querySelector('a:not([hidden])');
  by('no-result').hidden=!!list.querySelector('a:not([hidden])');
 };
 by('search').onkeydown=e=>{if(e.key==='Enter')list.querySelector('a:not([hidden])')?.click()};
 function render(){
  const {w,h}=field.plan(key),isn=key.startsWith('isn'),extra=key==='limiter'?20:key==='osl'?18:8;
  const scale=Math.min(432/(w+(key==='lpad'||key==='coil'||key==='osl'?18:0)),416/(h+extra));
  const ox=360-w*scale/2,oy=236-h*scale/2-(key==='lisn'?7:0);
  const at=([x,y])=>[ox+x*scale,oy+y*scale];
  const left={lisn:['J20','J1','J2'],limiter:['J1'],lpad:['J1','J3'],osl:['J1','J2','J8','J9','J6','J4'],coil:['J1','J3']};
  const right={lisn:['J4','J3','J5'],limiter:['J2'],lpad:['J2','J4'],osl:['J7','J12','J3','J10','J11','J5','J13'],coil:['J2']};
  const rows=isn?[['J1','J5'],['SW1','J10','J20']]:[left[key],right[key]];
  const ys=isn?[[59,411],[55,126,201]]:({
   lisn:[[220,304,381],[185,283,420]],limiter:[[88],[382]],lpad:[[161,312],[161,312]],
   osl:[[82,143,202,262,322,384],[46,108,170,232,294,356,418]],coil:[[181,314],[181]]})[key];
  if(key==='lisn'&&ref.startsWith('JP')){
   rows[0]=['JP10','JP11','JP12','JP13','JP14','JP3','JP16'];
   rows[1]=['JP1','JP2','JP15','JP4','JP5','JP6','JP17'];
   ys[0]=[47,112,173,234,296,358,420];ys[1]=[87,181,234,283,332,381,430];
  }
  let lines='',tags='',points='';
  rows.forEach((row,i)=>row.forEach((r,j)=>{
   const p=SNAP.P[key].find(p=>p.ref===r),on=ref===r&&!focus;
   const px=i?651:69,py=ys[i][j],c=on?'#d76a1b':'#203e44';
   const [x,y]=at(connectorPoint(key,r)),x1=px+(i?-57:57);
   const pts=portPoints(key,r).map(at);
   const wire='M'+x1+' '+py+' H'+(x1+(i?-12:12))+' L'+x+' '+y+pts.map(pt=>' M'+x+' '+y+' L'+pt.join(' ')).join('');
   const href='<a href="#b/'+current+'/'+r+'" data-port="'+r+'" aria-label="'+r+' '+portName(key,p)+'">';
   lines+='<path d="'+wire+'" stroke="white" stroke-width="4"/><path d="'+wire+'" stroke="'+c+'" stroke-width="1.8"/>';
   points+=href+pts.map(([cx,cy])=>on?markPoint(cx,cy,Math.max(8,Math.min(16,scale*(pts.length===2?6:3)))):'<circle cx="'+cx+'" cy="'+cy+'" r="4.6" fill="'+c+'" stroke="white" stroke-width="2"/>').join('')+'</a>';
   tags+=href+'<rect x="'+(px-57)+'" y="'+(py-22)+'" width="114" height="44" rx="7" fill="'+(on?'#18383d':'#fff')+'" stroke="'+c+'" stroke-width="'+(on?3:1.5)+'"/><text x="'+px+'" y="'+(py-3)+'" font-size="18" font-weight="800" fill="'+(on?'white':c)+'">'+r+'</text><text x="'+px+'" y="'+(py+14)+'" font-size="14" font-weight="600" fill="'+(on?'#ffc984':'#45626b')+'">'+portName(key,p)+'</text></a>';
  }));
  if(!rows.flat().includes(ref)&&!focus)points+=markPoint(...at(connectorPoint(key,ref)),10);
  let drawing=cadImage(key,ox,oy,scale);
  if(angle)drawing='<image x="68" y="-19" width="584" height="509" href="assets/r5-'+key+'-angle.webp"/>';
  else if(focus)drawing+=markPoint(...at([focus.x,focus.y]),15);
  else if(marks)drawing+='<g fill="none" stroke-linejoin="round">'+lines+'</g>'+points+tags;
  by('pcb').innerHTML='<svg viewBox="0 0 720 472" text-anchor="middle" aria-label="'+current+' '+(angle?'사선 보기':ref+' 단자 위치')+'">'+drawing+'</svg>';
  by('face').setAttribute('aria-pressed',!angle);by('oblique').setAttribute('aria-pressed',angle);
  by('markers').hidden=angle;by('markers').textContent=focus?'단자 보기':marks?'번호 숨기기':'번호 보기';
  by('scene-label').textContent=focus?focus.ref+' · '+focus.value:angle?'KiCad 3D · 사선':'KiCad 3D · 부품면';
  if(zoom.open)enlarge();
 }
 function enlarge(){
  const svg=by('pcb').firstElementChild.cloneNode(true);
  svg.style.width=(magnify*100)+'%';
  by('large-scene').replaceChildren(svg);
  by('large-title').textContent=current+'  '+SNAP.B[current].title+'  /  '+by('scene-label').textContent;
  by('bigger').textContent=magnify===1?'2배 확대':'전체 보기';
 }
 by('face').onclick=()=>{angle=false;render()};
 by('portnav').onclick=e=>{
  if(e.target.closest('a')?.hash===location.hash){angle=false;marks=true;focus=null;render()}
 };
 by('oblique').onclick=()=>{angle=true;focus=null;render()};
 by('markers').onclick=()=>{marks=!!focus||!marks;focus=null;render()};
 by('board-zoom').onclick=()=>{magnify=1;enlarge();zoom.showModal()};
 by('bigger').onclick=()=>{magnify=3-magnify;enlarge()};
 by('large-scene').onclick=e=>{if(e.target.closest('a'))zoom.close()};
 by('component-list').onclick=e=>{
  const item=e.target.closest('[data-part]');if(!item)return;
  const name=item.dataset.part;
  if(SNAP.P[key].some(p=>p.ref===name)){location.hash='b/'+current+'/'+name;open(current,name)}
  else{focus=ASSEMBLY[key].parts.find(p=>p.ref===name);angle=false;render()}
  by('pcb').scrollIntoView({block:'center'});
 };
 function open(id,r){
  const b=SNAP.B[id],items=SNAP.P[b.key],n=boardIDs.indexOf(id);
  const p=items.find(x=>x.ref===r)||items.find(x=>x.ref===b.port)||items[0];
  ref=p.ref;key=b.key;current=id;chooser.value=id;focus=null;angle=false;marks=true;
  const a=ASSEMBLY[key].parts,part=a.find(v=>v.ref===ref);
  by('rev').textContent=id+' · '+b.code;
  by('board-title').innerHTML='<span>'+id+'</span> '+html(b.title);
  by('job').textContent=b.job;
  by('counter').textContent=(n+1)+' / 8';
  by('previous-board').href='#b/'+boardIDs[(n+7)%8];
  by('next-board').href='#b/'+boardIDs[(n+1)%8];
  for(const v of list.querySelectorAll('a'))v.hash==='#b/'+id?v.setAttribute('aria-current','page'):v.removeAttribute('aria-current');
  by('risk').textContent=b.risk;by('how').href=caseMenu.href(guide[id]);
  by('total-parts').textContent=a.length+'곳';
  by('port-count').textContent=items.length+'곳';
  by('component-list').innerHTML='<table><thead><tr><th>위치</th><th>값</th><th>제조사 품번</th><th>3D 모델</th></tr></thead><tbody>'+[...a].sort((a,b)=>a.ref.localeCompare(b.ref,'en',{numeric:true})).map(p=>'<tr><td><button data-part="'+p.ref+'">'+p.ref+'</button></td><td>'+html(p.value)+'</td><td>'+html(p.mpn||'자체 제작')+'</td><td>'+(p.origin==='cad'?'원본':'참고')+'</td></tr>').join('')+'</tbody></table>';
  by('portnav').innerHTML=items.map(x=>'<a href="#b/'+id+'/'+x.ref+'" title="'+html(portName(key,x))+'" '+(p===x?'aria-current="true"':'')+'>'+x.ref+'</a>').join('');
  const type=portName(key,p),con=type.includes('바나나')?'바나나':part?.mpn==='142-0701-851'?'SMA':type.includes('단자대')?'나사':ref==='J20'?'JST PH 2핀':type.includes('RJ45')?'RJ45':ref.startsWith('JP')?'헤더':type;
  const wire=wiring.forPort(id,ref);
  by('ports').innerHTML='<div class="porthead">'+plug(con)+'<div><b>'+ref+'　'+html(type)+'</b><small>'+html(part?.mpn||p.value)+(part?.origin==='reference'?' · 참고 외형':'')+'</small></div></div>'+
   '<div class="port-info">'+partFocus(key,ref)+'<p>'+html(p.desc)+'</p></div>'+
   '<table><thead><tr><th>핀</th><th>회로 신호</th></tr></thead><tbody>'+Object.entries(p.pins).map(([n,v])=>'<tr><th scope="row">'+html(n)+'</th><td>'+html(v)+'</td></tr>').join('')+'</tbody></table>'+
   (wire?'<a class="jump" href="'+wire+'">배선에서 양쪽 핀 보기 '+icon('arrow')+'</a>':'<a class="jump" href="'+caseMenu.href(ref.startsWith('JP')?'switch':guide[id])+'">해당 절차 보기 '+icon('arrow')+'</a>');
  render();
  return '#b/'+id+'/'+ref;
 }
 return {open,get id(){return current}};
})();

/* Current R5 cable endpoints. External equipment pin numbers depend on its model. */
const wiring=(()=>{
 const host=by('wiring');let mode='lisn',pairs='4',power='banana',receiver='load',selected='';
 const endpoint=(id,ref)=>({id,ref});
 function cables(active=mode,n=pairs,feed=power,output=receiver){
  return cableList(active,String(n),feed,output);
 }
 function cableList(mode,pairs,power,receiver){
  const out=[],isn='02-'+pairs+'P';
  if(mode!=='isn')out.push(
   {id:'W1',name:'전원 입력',a:endpoint('supply','출력'),b:endpoint('01',power==='banana'?'J1':'J2'),kind:'power'},
   {id:'W2',name:'센서 전원',a:endpoint('01',power==='banana'?'J3':'J4'),b:endpoint('dut','전원'),kind:'power'},
   {id:'W3',name:'LISN RF',a:endpoint('01','J5'),b:endpoint('05A','J1'),kind:'rf'},
   {id:'W4',name:'LISN 수신',a:endpoint('05A','J2'),b:endpoint(receiver==='load'?'loadA':'rxA',receiver==='load'?'50 Ω':'RF 입력'),kind:'rf'},
   {id:'W5',name:'LISN 표시 5 V',a:endpoint('ledA','5 V'),b:endpoint('01','J20'),kind:'led'});
  if(mode!=='lisn')out.push(
   {id:'W6',name:'센서 이더넷',a:endpoint('dut','RJ45'),b:endpoint(isn,'J1'),kind:'ethernet'},
   {id:'W7',name:'상대 장비 이더넷',a:endpoint(isn,'J5'),b:endpoint('ae','RJ45'),kind:'ethernet'},
   {id:'W8',name:'ISN RF',a:endpoint(isn,'J10'),b:endpoint('05B','J1'),kind:'rf'},
   {id:'W9',name:'ISN 수신',a:endpoint('05B','J2'),b:endpoint(receiver==='load'?'loadB':'rxB',receiver==='load'?'50 Ω':'RF 입력'),kind:'rf'},
   {id:'W10',name:'ISN 표시 5 V',a:endpoint('ledB','5 V'),b:endpoint(isn,'J20'),kind:'led'});
  return out;
 }
 const names={supply:'시험 전원',dut:'시험 대상 / 센서',ae:'통신 상대 장비',loadA:'05A용 50 Ω 부하',loadB:'05B용 50 Ω 부하',rxA:'05A용 수신 입력 P1',rxB:'05B용 수신 입력 P2',ledA:'독립 표시 전원 A',ledB:'독립 표시 전원 B'};
 function info(e){const b=SNAP.B[e.id];return b?SNAP.P[b.key].find(p=>p.ref===e.ref):null}
function vtext(x,y,t,size=15,w=600,fill='var(--ink)',anchor='middle',extra=''){
 return '<text x="'+x+'" y="'+y+'" font-size="'+size+'" font-weight="'+w+'" fill="'+fill+'" text-anchor="'+anchor+'" '+extra+'>'+esc(t)+'</text>';
}
function box(x,y,w,h,r=8,fill='white',stroke='var(--line)',sw=1,extra=''){
 return '<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="'+r+'" fill="'+fill+'" stroke="'+stroke+'" stroke-width="'+sw+'" '+extra+'/>';
}
const path=(d,color,sw=2,extra='')=>'<path fill="none" d="'+d+'" stroke="'+color+'" stroke-width="'+sw+'" stroke-linejoin="round" stroke-linecap="round" '+extra+'/>';
 const ink='#17353b',sub='#536e75',teal='#126e64',usb='#18887c',copper='#b15b22',metal='#dae5e7',paper='#fff',warn='#a74d21';
 const t=vtext,rect=box,ln=path;
 const bg=(x,y,w,h,r,c)=>rect(x,y,w,h,r,c,'none',0);
 const dot=(x,y,r,c,stroke='none',sw=1)=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+c+'" stroke="'+stroke+'" stroke-width="'+sw+'"/>';
 const oval=(x,y,rx,ry,c)=>'<ellipse cx="'+x+'" cy="'+y+'" rx="'+rx+'" ry="'+ry+'" fill="'+c+'"/>';
 const shift=(x,y,s)=>'<g transform="translate('+x+' '+y+')">'+s+'</g>';
 function equipment(key,x,y,name,caption=''){
  let a='',ww=94,h=64;
  const face=(ww=94,hh=55)=>bg(-ww/2+2,-hh/2+5,ww,hh,6,'#b9cacc')+rect(-ww/2,-hh/2,ww,hh,6,'#f2f6f7','#708a90',1.4);
  const jack=(x,y)=>dot(x,y,6,'#bb8b43','#89632b')+dot(x,y,3.1,'#fbefc6')+dot(x,y,1.2,ink);
  if(key==='psu'||key==='led'){
   a=face()+bg(-40,-20,52,27,2,ink)+t(-14,-2,key==='psu'?'DC':'5.0',16,700,'#8ee6c3')+dot(27,-6,12,metal,sub,1.5)+ln('M27-15v5',ink,2.7)+dot(-30,17,5.5,'#aa4731')+dot(-12,17,5.5,ink)+bg(18,13,17,7,2,'#71898d');
  }else if(key==='sensor'){
   ww=68;h=78;
   a=oval(0,31,33,8,'#b6c9cb')+bg(-32,-24,64,54,1,ink)+oval(0,27,32,8,ink)+bg(-32,-15,64,20,1,'#295059')+oval(0,5,32,7,'#295059')+bg(-25,-13,6,18,2,'#5a8085')+bg(5,-13,2,20,1,'#427077')+oval(0,-24,32,8,'#9ab2b5')+oval(0,-26,31,7,'#d9e5e5')+dot(0,-26,3,teal)+bg(-9,18,18,4,2,'#84d5bf');
  }else if(key==='peer'){
   a=face(95,46)+bg(-39,-16,78,11,3,'#cbdadd')+arr(4).map(j=>bg(-40+j*21,1,16,14,2,ink)+bg(-37+j*21,2,10,6,1,'#829da1')+dot(-32+j*21,-10,2,teal)).join('');
  }else if(key==='P1'||key==='P2'){
   // Show only the selected input, so a line from the left never suggests P1 for both paths.
   h=50;
   a=face(98,h)+bg(-45,-20,90,39,4,ink)+jack(-33,0)+t(9,-5,'LibreVNA',12,720,paper)+t(9,13,key,17,720,'#a6f2df');
  }else if(key==='vna'){
   a=face(98,50)+bg(-45,-20,90,37,4,ink)+t(0,-7,'LibreVNA',12,720,paper)+jack(-33,7)+jack(33,7)+t(-15,11,'1',10,600,metal)+t(15,11,'2',10,600,metal)+dot(0,8,2,'#8cb4aa');
  }else if(key==='load'){
   ww=63;h=34;
   a=field.term(0,0,.415,false);
  }
  const head=-h/2-15;
  let b=a+t(0,head,name,16,720,ink);
  if(caption)b+=t(0,h/2+23,caption,13.5,560,['vna','P1','P2'].includes(key)?warn:sub);
  return shift(x,y,b);
 }
 function end(e){
  const b=SNAP.B[e.id],p=info(e);
  if(!b){
   const key={dut:'sensor',ae:'peer',supply:'psu',ledA:'led',ledB:'led',rxA:'P1',rxB:'P2',loadA:'load',loadB:'load'}[e.id];
   return '<div class="wire-end"><h3>'+names[e.id]+'</h3><svg viewBox="-100 -68 200 136">'+equipment(key,0,0,'')+'</svg><b>'+e.ref+'</b><p>외부 장비의 핀 번호와 방향은 장비 표시와 매뉴얼로 확인한다.</p></div>';
  }
  const key=b.key,{w,h}=field.plan(key),s=Math.min(220/(w+20),146/(h+20)),x=153-w*s/2,y=84-h*s/2;
  return '<div class="wire-end"><h3><a href="#b/'+e.id+'/'+e.ref+'">'+e.id+' '+e.ref+' · '+portName(key,p)+' ↗</a></h3><svg viewBox="0 0 306 168">'+cadImage(key,x,y,s)+portPoints(key,e.ref).map(([a,b])=>markPoint(x+a*s,y+b*s,8)).join('')+'</svg><b>'+html(p.value)+'</b><p>'+html(p.desc)+'</p></div>';
 }
 function select(id,wires=cables(),nPairs=pairs){
  const w=wires.find(w=>w.id===id)||wires[0];
  if(!host.hidden){
   selected=w.id;
   host.querySelectorAll('[data-wire]').forEach(e=>e.setAttribute('aria-pressed',String(e.dataset.wire===selected)));
  }
  const title=e=>(SNAP.B[e.id]?e.id:names[e.id])+' '+e.ref;
  let mappings=[];
  if(w.kind==='rf')mappings=[['중심 접점','1 · '+(info(w.a)?.pins['1']||'RF 신호'),'1 · '+(info(w.b)?.pins['1']||'RF 신호')],['외피 / 접지','2 · GND','2 · GND']];
  if(w.kind==='power'||w.kind==='led')mappings=[['+선',info(w.a)?'1 · '+info(w.a).pins['1']:'기기 + 출력',info(w.b)?'1 · '+info(w.b).pins['1']:'센서 + 입력'],['−선 / 귀환',info(w.a)?'2 · '+info(w.a).pins['2']:'기기 − 출력',info(w.b)?'2 · '+info(w.b).pins['2']:'센서 − 입력']];
  if(w.kind==='ethernet')mappings=Array.from({length:8},(_,i)=>{const n=String(i+1),used=String(nPairs)==='4'||['1','2','3','6'].includes(n);return ['핀 '+n,(info(w.a)?.pins[n]||'RJ45 '+n),(info(w.b)?.pins[n]||'RJ45 '+n)+(used?'':' · 2쌍판 미연결')]});
  if(w.kind==='ethernet')mappings.push(['금속 실드',info(w.a)?.pins.SH||'케이블 실드',info(w.b)?.pins.SH||'케이블 실드']);
  by('wire-detail').innerHTML='<h2>'+w.id+' · '+w.name+'</h2><div class="wire-ends">'+end(w.a)+end(w.b)+'</div><table><thead><tr><th>연결</th><th>'+title(w.a)+'</th><th>'+title(w.b)+'</th></tr></thead><tbody>'+mappings.map(r=>'<tr>'+r.map(c=>'<td>'+html(c)+'</td>').join('')+'</tr>').join('')+'</tbody></table><p class="wire-note">'+(w.kind==='ethernet'?'번호는 커넥터 핀 번호다. 양 끝 1:1인 비PoE 케이블을 사용한다. 2쌍판은 1·2·3·6번만 연결된다. 접촉면과 납땜면을 혼동하지 않는다.':w.b.id.startsWith('rx')?'기동·종료를 포함해 보호·접지·감도를 확인한 조건만 쓴다. 모든 전원과 RF를 끄고 방전한 후 시험 부하를 빼고 J2를 수신기에 연결한다. SA 전용·TG 끔. 기동부터 종료까지 결선을 유지한다. 통전 중 동축을 빼지 않는다.':w.kind==='rf'?'SMA 중심은 신호, 외피는 접지다. 그림의 1·2는 PCB 패드 번호이며 외부 부하·수신기는 중심·외피로 확인한다.':w.kind==='led'?'5 V 표시 전용이다. DUT 전원 또는 USB에 임의로 합치지 않는다.':'바나나와 단자대는 병렬이다. 선택한 한 곳만 사용하며 미사용 쪽에도 전압이 걸린다.')+'</p>';
 }

 const modal=by('wire-modal'),narrow=matchMedia('(max-width:760px)');
 narrow.addEventListener('change',()=>{if(!host.hidden)draw()});
 const colors={rf:'#344d52',power:'#bd562d',ethernet:'#3c739d',led:'#168473'};
 function diagram(wires){
  const both=mode==='both',I='02-'+pairs+'P',rx=receiver==='receiver';
  let devices='',lines='',tags='';
  function board(id,x,y,s,rot,title,ty,tx=x){
   const k=SNAP.B[id].key,{w,h}=field.plan(k);
   devices+='<a href="#b/'+id+'"><g transform="translate('+x+' '+y+') rotate('+rot+')">'+cadImage(k,-w*s/2,-h*s/2,s)+'</g>'+t(tx,ty,title,18,750,teal)+'</a>';
   return r=>{
    let [a,b]=connectorPoint(k,r);
    a=(a-w/2)*s;b=(b-h/2)*s;
    return rot?[x+b,y-a]:[x+a,y+b];
   };
  }
  function cable(n,pts,lx,ly,label){
   const id='W'+n,w=wires.find(v=>v.id===id),c=colors[w.kind],d='M'+pts.map(p=>p.join(' ')).join(' L');
   const a=pts[0],b=pts.at(-1);
   lines+='<g class="strand" data-cable="'+id+'">'+ln(d,'white',5.8)+ln(d,c,2.65,'class="cable"')+ln(d,'transparent',20)+
    [a,b].map(([x,y])=>dot(x,y,4.7,'white',c,2.2)).join('')+'</g>';
   const width=label.length*7.1+44;
   tags+='<g tabindex="0" role="button" aria-label="'+id+' '+w.name+'" data-wire="'+id+'">'+
    rect(lx-width/2,ly-14,width,28,6,'white','#ccdadd')+t(lx,ly+5,id+'  '+label,14,700,c)+'</g>';
  }
  function receive(a,point,y,bx,ex){
   const br=board('05'+a,bx,y,both?1.55:2.04,-90,'05'+a+' 보호',y+(both?54:65));
   const to=br('J1'),from=br('J2'),end=ex-(rx?51:32);
   devices+=equipment(rx?(a==='A'?'P1':'P2'):'load',ex,y,rx?'검증 후 수신':'50 Ω',rx?'SA 전용 · TG 끔':'05'+a+'용 시험 부하');
   cable(a==='A'?3:8,[point,[point[0],y],to],(point[0]+to[0])/2,y,(a==='A'?'J5':'J10')+' → J1');
   const mid=(from[0]+end)/2;
   cable(a==='A'?4:9,[from,[end,y]],mid,y,'J2');
  }
  const banana=power==='banana',inlet=banana?'J1':'J2',outlet=banana?'J3':'J4';
  if(narrow.matches){
   const sensorY=mode==='isn'?78:371;
   devices+=equipment('sensor',295,sensorY,'시험 대상',mode==='isn'?'센서 · 별도 전원':'센서');
   if(mode!=='isn'){
    const base=board('01',280,135,.79,0,'01 LISN',38);
    const inPt=base(inlet),outPt=base(outlet),led=base('J20'),sma=base('J5');
    devices+=equipment('psu',64,inPt[1],'시험 전원')+equipment('led',64,65,'표시 5 V A');
    cable(1,[[112,inPt[1]],inPt],157,inPt[1],inlet);
    cable(5,[[112,65],[181,65],[181,led[1]],led],181,102,'J20');
    cable(2,[outPt,[382,outPt[1]],[382,sensorY],[330,sensorY]],382,269,outlet);
    const a=board('05A',79,309,1.54,0,'05A',312,147);
    cable(3,[sma,[sma[0],230],[79,230],a('J1')],207,230,'J5 → J1');
    devices+=equipment(rx?'P1':'load',79,447,'',rx?'검증 후 P1':'05A용 50 Ω 부하');
    cable(4,[a('J2'),[79,rx?422:430]],79,386,'J2');
   }
   if(mode!=='lisn'){
    const cy=sensorY+318,base=board(I,94,cy,1.1,0,I+' ISN',cy-141,151);
    const input=base('J1'),output=base('J5'),led=base('J20'),sma=base('J10');
    const bend=sensorY+140;
    cable(6,[[260,sensorY],[212,sensorY],[212,bend],[input[0],bend],input],212,sensorY+65,'J1');
    devices+=equipment('peer',output[0],cy+232,'','통신 상대 · 비PoE');
    cable(7,[output,[output[0],cy+208]],output[0],cy+164,'J5');
    const b=board('05B',320,sma[1],1.52,0,'05B',sma[1]-52);
    cable(8,[sma,[253,sma[1]],[253,sma[1]-36],[320,sma[1]-36],b('J1')],212,sma[1],'J10');
    devices+=equipment(rx?'P2':'load',320,cy+79,'',rx?'검증 후 P2':'05B용 50 Ω 부하');
    cable(9,[b('J2'),[320,cy+(rx?54:62)]],320,cy+6,'J2');
    devices+=equipment('led',307,cy+229,'표시 5 V B');
    cable(10,[led,[212,led[1]],[212,cy+229],[259,cy+229]],212,cy+83,'J20');
   }
   return '<svg class="network" viewBox="0 0 420 '+(mode==='lisn'?509:sensorY+614)+'" aria-label="R5 세로 배선도">'+devices+lines+tags+'</svg>';
  }
  const dx=both?530:mode==='isn'?109:996;
  let dy=252;
  if(mode!=='isn'){
   const cx=both?297:480,cy=both?222:160,base=board('01',cx,cy,both?.91:1.18,0,'01 LISN',both?118:30);
   const input=base(inlet),output=base(outlet),led=base('J20');
   dy=output[1];const sx=both?72:109,elbow=both?179:300;
   devices+=equipment('psu',sx,input[1],'시험 전원','DC 출력')+equipment('led',sx,70,'표시 전원 A','독립 5 V');
   cable(1,[[sx+48,input[1]],input],both?161:253,input[1],inlet);
   cable(2,[output,[dx-34,dy]],both?443:790,dy,both?outlet:outlet+' → DUT');
   cable(5,[[sx+44,70],[elbow,70],[elbow,led[1]],led],both?elbow:229,both?145:70,'J20');
   receive('A',base('J5'),both?411:363,both?580:805,both?843:1065);
  }
  if(mode!=='lisn'){
   const cx=both?805:538,cy=both?238:267,scale=both?.95:1.54;
   const br=board(I,cx,cy,scale,-90,I+' ISN',cy+(pairs==='4'?63:54)*scale+31);
   const input=br('J1'),output=br('J5'),led=br('J20'),ax=both?1094:1067;
   if(!both)dy=input[1];
   const j=both?615:245;
   devices+=equipment('peer',ax,output[1],'통신 상대 장비','비PoE LAN');
   cable(6,[[dx+34,dy],[j,dy],[j,input[1]],input],(j+input[0])/2,input[1],'J1');
   cable(7,[output,[ax-48,output[1]]],(output[0]+ax-48)/2,output[1],'J5 · LAN');
   const lx=both?527:134,ly=both?73:75;
   devices+=equipment('led',lx,ly,'표시 전원 B','독립 5 V');
   const turn=both?670:331;
   const rail=led[1]-(both?42:65);
   cable(10,[[lx+44,ly],[turn,ly],[turn,rail],[led[0],rail],led],(lx+44+turn)/2,ly,'J20');
   receive('B',br('J10'),both?73:75,both?927:803,1090);
  }
  devices+=equipment('sensor',dx,dy,'시험 대상',mode==='isn'?'센서 · 별도 전원':'센서');
  return '<svg class="network" viewBox="0 0 1180 '+(both?498:453)+'" aria-label="R5 배선도">'+devices+lines+tags+'</svg>';
 }
 function draw(){
  const wires=cables(),isn=mode==='isn',both=mode==='both';
  const param=(id,label,options)=>'<label>'+label+' <select data-setting="'+id+'">'+Object.entries(options).map(([k,v])=>'<option value="'+k+'">'+v+'</option>').join('')+'</select></label>';
  const labels={lisn:'LISN 단독',isn:'ISN 단독',both:'LISN + ISN'};
  host.innerHTML='<div class="wire-controls">'+Object.entries(labels).map(([k,v])=>'<button data-mode="'+k+'" aria-pressed="'+(mode===k)+'">'+v+'</button>').join('')+
   '<a class="verify-link" href="#verify/'+(isn?'isn/1/'+pairs+'d':'lisn/1')+'">신호 주입 검증 ↗</a><div class="wire-settings">'+(isn||both?param('pairs','ISN',{'2':'2쌍','4':'4쌍'}):'')+(!isn?param('power','전원',{banana:'바나나 J1·J3',terminal:'단자대 J2·J4'}):'')+
   param('receiver','05 출력',{load:'첫 시험 · 50 Ω 부하',receiver:'검증 후 · 05로 수신'})+'</div></div>'+
   '<div class="wire-paper"><div class="wire-heading"><h2>'+({lisn:'전원선을 통해 전달되는 잡음',isn:'이더넷 케이블의 공통 모드 잡음',both:'센서 전원선과 이더넷 동시 연결'})[mode]+'</h2><small>선이나 W 번호를 눌러 양쪽 단자와 핀을 확인하세요.</small><a href="#use/'+(isn?'isn':'lisn')+'/1">그림 사용법 ↗</a></div>'+
   '<div class="network-scroll">'+diagram(wires)+'</div>'+
   '<div class="wire-footer"><b>'+(receiver==='load'?'수신기 분리':'검증 후에만 연결')+'</b><span>전원과 RF를 끄고 방전 후 결선합니다. '+(receiver==='load'?'보호·감도 검증 전에는 05 출력을 독립 정격 50 Ω 시험 부하로 끝내고 수신기와 일상용 PC를 분리합니다.':'기동·종료까지 검증한 조건에서만 시험 부하를 빼고 각 05 J2를 수신기에 잇습니다. SA 전용·TG 끔. 기동부터 종료까지 결선을 유지합니다. 통전 중 동축 탈착 금지.')+'</span>'+(receiver==='load'?'<a href="#guide/safe">첫 연결 검증 ↗</a>':'<a href="#guide/receive/4">05 수신 결선 ↗</a>')+'</div></div>'+
   '<div class="wire-list">'+wires.map(w=>'<button data-wire="'+w.id+'"><b style="color:'+colors[w.kind]+'">'+w.id+'</b> '+w.name+'</button>').join('')+'</div>'+
   '<p class="ground">접지 기준면과 스트랩은 실물 배치에 맞춰 연결하고 DUT 전류가 동축 외피·USB로 우회하지 않는지 확인합니다. '+(mode!=='lisn'?'PoE는 사용하지 않습니다. ':'')+'기판 그림은 부품 식별용 KiCad 렌더입니다.</p>';
  for(const [k,v] of Object.entries({pairs,power,receiver})){
   const el=host.querySelector('[data-setting='+k+']');if(el)el.value=v;
  }
 }
 function url(id=''){
  return '#wire/'+mode+'/'+id+'/'+[pairs,power,receiver].join('-');
 }
 function inspect(id){
  if(!cables().some(w=>w.id===id))return;
  select(id);history.replaceState(null,'',url(id));
  modal.showModal();modal.scrollTop=0;
 }
 modal.addEventListener('close',()=>{
  if(!host.hidden&&!modal.open)history.replaceState(null,'',url());
 });
 modal.addEventListener('click',e=>{
  const rect=modal.getBoundingClientRect();
  if(e.target===modal&&(e.clientX<rect.left||e.clientX>rect.right||e.clientY<rect.top||e.clientY>rect.bottom))modal.close();
 });
 function change(){draw();history.replaceState(null,'',url())}
 host.addEventListener('click',e=>{
  const v=e.target.closest('[data-wire],[data-cable],[data-mode]')?.dataset;if(!v)return;
  if(v.mode){mode=v.mode;change()}else inspect(v.wire||v.cable);
 });
 host.addEventListener('keydown',e=>{const w=e.target.closest('svg [data-wire]');if(w&&['Enter',' '].includes(e.key)){e.preventDefault();inspect(w.dataset.wire)}});
 host.addEventListener('change',e=>{const k=e.target.dataset.setting,v=e.target.value;if(k==='pairs')pairs=v;if(k==='power')power=v;if(k==='receiver')receiver=v;change()});
 return {
  equipment,end,vtext,box,path,sub,
  inspectStep(id,n,feed,output){
   const wires=cables('both',n,feed,output);
   if(!wires.some(w=>w.id===id))return;
   select(id,wires,n);
   modal.showModal();modal.scrollTop=0;
  },
  open(m,w,setting=''){
   mode=['lisn','isn','both'].includes(m)?m:'lisn';
   const [n,p,r]=setting.split('-');
   if(['2','4'].includes(n))pairs=n;
   if(['banana','terminal'].includes(p))power=p;
   if(['load','receiver'].includes(r))receiver=r;
   draw();if(w)inspect(w);
  },
  forPort(id,ref){
   const a=id==='01'||id==='05A';
   const n=id==='01'?{J1:1,J2:1,J3:2,J4:2,J5:3,J20:5}[ref]:id.startsWith('02')?{J1:6,J5:7,J10:8,J20:10}[ref]:id.startsWith('05')?(id==='05A'?3:8)+(ref==='J2'?1:0):0;
   if(!n)return '';
   return '#wire/'+(a?'lisn':'isn')+'/W'+n+'/'+(id==='02-2P'?2:4)+'-'+(id==='01'&&['J2','J4'].includes(ref)?'terminal':'banana')+'-load';
  },
  get id(){return mode},get pairs(){return +pairs},
  fromBoard(id){
   if(id.startsWith('02'))return '#wire/isn//'+id[3]+'-banana-load';
   if(id==='05B')return '#wire/isn//'+pairs+'-banana-load';
   if(id==='01'||id==='05A')return '#wire/lisn//'+pairs+'-'+power+'-load';
   return url();
  }
 };
})();
