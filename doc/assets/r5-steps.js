/* R5 on-screen steps. Each scene follows one item on the printable checklist. */
const benchSteps=(()=>{
 const {vtext:t,box:r,path:l,equipment:device}=wiring;
 const ink='#163942',green='#087766',blue='#24679c',rust='#ac4719',gold='#d68524',muted='#526e76';
 const number=n=>String(n).padStart(2,'0');
 const dot=(x,y,c,size=6)=>`<circle cx="${x}" cy="${y}" r="${size}" fill="${c}" stroke="white" stroke-width="2.5"/>`;
 const group=(x,y,art,s=1)=>`<g transform="translate(${x} ${y}) scale(${s})">${art}</g>`;
 const svg=(w,h,art,desc)=>`<svg viewBox="0 0 ${w} ${h}" role="group" aria-label="${desc}">${art}</svg>`;
 const head=(x,y,s,c=ink,size=19)=>t(x,y,s,size,730,c);
 const small=(x,y,s,c=muted)=>t(x,y,s,16,620,c);
 const arrow=(x,y,c=green)=>group(x,y,l('M-16 0H14M4 -10L14 0L4 10',c,3));
 const cross=(x,y)=>group(x,y,`<circle r="20" fill="#fff3e8" stroke="${rust}" stroke-width="2"/>`+l('M-8-8L8 8M8-8L-8 8',rust,4));
 const seal=(x,y)=>group(x,y,`<circle r="19" fill="${green}" stroke="white" stroke-width="3"/>`+l('M-8-1L-2 6L9-7','white',3.8));
 const tag=(x,y,s,c=green,w=128)=>r(x-w/2,y-16,w,32,7,'#fff',c,1.4)+head(x,y+6,s,c,17);
 const img=(key,x,y,w)=>`<image x="${x-w/2}" y="${y-w/2}" width="${w}" height="${w}" href="assets/r5-${key}-angle.webp"/>`;
 const state={pairs:4,feed:'terminal',pad:'A',shield:0};
 const mobile=matchMedia('(max-width:620px)');
 const rfKey=n=>'isn'+n;
 const inspectAttr=(id,name,opt)=>`role="button" class="step-trace" data-contact="W${id}" data-pairs="${opt.pairs}" data-feed="${opt.feed}" tabindex="0" aria-label="W${id} · ${name} 양쪽 단자와 핀"`;
 function trace(id,pts,x,y,label,c,opt,w=132){
  const d='M'+pts.map(p=>p.join(' ')).join(' L');
  return `<g ${inspectAttr(id,label,opt)}>`+l(d,'white',9)+l(d,c,4)+l(d,'transparent',26)+dot(...pts[0],c)+dot(...pts.at(-1),c)+tag(x,y,label,c,w)+'</g>';
 }
 function mark(key,x,y,k,ref){
  return portPoints(key,ref).map(([u,v])=>markPoint(x+k*u,y+k*v,9)).join('');
 }
 function board(key,x,y,k,angle=0){
  const {w,h}=field.plan(key);
  const art=`<g transform="translate(${x} ${y}) rotate(${angle})">${cadImage(key,-w*k/2,-h*k/2,k)}</g>`;
  const pt=ref=>{
   const [u,v]=connectorPoint(key,ref),dx=(u-w/2)*k,dy=(v-h/2)*k;
   return angle===-90?[x+dy,y-dx]:[x+dx,y+dy];
  };
  return {art,pt};
 }
 function rfRow(isn,opt){
  const key=isn?rfKey(opt.pairs):'lisn',ref=isn?'J10':'J5',rx=isn?'05B':'05A';
  const source=board(key,113,93,isn?.68:.74,isn?0:-90),limiter=board('limiter',450,93,2.45,-90);
  const [x,y]=source.pt(ref),[a,b]=limiter.pt('J1'),out=limiter.pt('J2');
  const c=isn?blue:green;
  const p=source.art+limiter.art+device('load',747,93,'정격 시험 부하')+
   head(113,196,isn?'02 ISN · '+opt.pairs+'P':'01 LISN',c)+head(450,185,rx+' 보호판',c)+head(747,160,'50 Ω 하나',c)+
   trace(isn?8:3,[[x,y],[213,y],[213,b],[a,b]],304,b,ref+' → J1',c,opt,135)+
   trace(isn?9:4,[out,[715,93]],613,93,'J2 → 50 Ω',c,opt,140);
  return p;
 }
 function protection(opt,both=false,isn=false){
  if(mobile.matches){
   const row=b=>{
    const a=board(b?rfKey(opt.pairs):'lisn',51,92,b?.59:.45,b?0:-90),m=board('limiter',226,92,1.5,-90);
    const ref=b?'J10':'J5',[x,y]=a.pt(ref),c=b?blue:green;
    return a.art+m.art+device('load',386,92,'')+
     head(57,185,b?'02 · '+opt.pairs+'P':'01',c)+head(218,185,b?'05B':'05A',c)+head(386,185,'50 Ω',c)+
     trace(b?8:3,[[x,y],[134,y],[134,92],m.pt('J1')],145,92,ref+' → J1',c,opt,89)+
     trace(b?9:4,[m.pt('J2'),[354,92]],301,92,'J2 →',c,opt,70);
   };
   return svg(440,both?405:209,row(isn)+(both?l('M20 202H420','#b7ced1',1)+group(0,203,row(true)):''),'05와 시험 부하 결선');
  }
  if(!both)return svg(840,237,group(0,12,rfRow(isn,opt)),'보호판을 거쳐 독립 시험 부하로 연결');
  return svg(840,360,group(40,0,rfRow(false,opt),.9)+l('M40 181H800','#cfdddf',1.5,'stroke-dasharray="4 6"')+
   group(40,179,rfRow(true,opt),.9),'01 J5에서 05A, 02 J10에서 05B로 각각 연결하는 두 경로');
 }
 function supply(opt){
  if(mobile.matches)return compactMap(opt,false);
  const banana=opt.feed==='banana',a=banana?'J1':'J2',b=banana?'J3':'J4';
  const base=board('lisn',419,146,1.21);
  const [x,y]=base.pt(a),[u,v]=base.pt(b),entry=banana?y:y+36;
  return svg(840,311,head(419,19,'01 LISN · 부품면')+base.art+
   device('psu',83,145,'시험 전원','출력 끔')+device('sensor',757,145,'센서','DUT')+
   trace(1,[[128,145],[157,145],[157,entry],[x,entry],[x,y]],219,entry,'전원 → '+a,rust,opt,131)+
   trace(2,[[u,v],[683,v],[683,145],[725,145]],612,v,b+' → 센서',rust,opt,131)+
   small(222,85,banana?'빨강 +   검정 −':'왼쪽 +   오른쪽 −',rust)+
   small(618,85,banana?'빨강 +   검정 −':'위 +   아래 −',rust)+
   head(420,300,'1번 +   /   2번 −',rust,17),'시험 전원과 센서를 01 양쪽 한 조에만 연결');
 }
 function ethernet(opt){
  if(mobile.matches)return compactMap(opt,true);
  const base=board(rfKey(opt.pairs),420,142,1.44,-90),[x,y]=base.pt('J1'),[a,b]=base.pt('J5');
  return svg(840,289,head(420,25,'02 ISN · '+opt.pairs+'P')+base.art+
   device('sensor',64,150,'센서','DUT')+device('peer',766,150,'통신 상대','비PoE')+
   trace(6,[[96,150],[116,150],[116,y],[x,y]],184,y,'센서 → J1',blue,opt,134)+
   trace(7,[[a,b],[698,b],[698,150],[720,150]],646,b,'J5 → 상대',blue,opt,130)+
   small(420,269,'RJ45 · '+(opt.pairs===2?'1·2 / 3·6':'1·2 / 3·6 / 4·5 / 7·8')+'　　J4 · J8 비움',blue),'RJ45 센서 쪽 J1, 상대 쪽 J5');
 }
 function displayPower(opt,sh){
  if(mobile.matches){
   const a=board(rfKey(opt.pairs),104,181,1.26),p=a.pt('J20');
   return svg(420,352,a.art+head(104,26,'02 · '+opt.pairs+'P')+device('led',326,76,'독립 표시 전원')+
    trace(10,[p,[296,p[1]],[296,93]],228,p[1],'J20',green,opt,82)+
    markPoint(...a.pt(sh?'D83':'D82'),9)+head(300,183,'1번 +5 V / 2번 귀환',ink,16)+
    ['D81  쌍 수 보조','D82  DATA','D83  SHIELD'].map((label,j)=>{
     const on=j===(sh?2:1);
     return dot(222,221+j*40,on?green:j===0?blue:'#c1cdcc',10)+t(243,227+j*40,label,17,710,on?green:ink,'start');
    }).join(''),'J20 전원과 표시 LED');
  }
  const base=board(rfKey(opt.pairs),400,148,1.06),[x,y]=base.pt('J20');
  const active=sh?'D83':'D82';
  return svg(840,295,base.art+head(400,21,'02 · '+opt.pairs+'P')+
   device('led',726,160,'독립 표시 전원','1번 +5 V / 2번 귀환')+
   trace(10,[[x,y],[620,y],[620,177],[696,177]],541,y,'J20',green,opt,86)+
   ['D81','D82','D83'].map((id,i)=>{
    const on=id===active,py=81+57*i;
    return dot(74,py,i===0?blue:on?green:'#bccbcc',10)+t(96,py+6,['D81   쌍 수 보조','D82   DATA','D83   SHIELD'][i],18,700,on?green:ink,'start')+
     (on?seal(257,py):'');
   }).join('')+markPoint(...base.pt(active),10)+small(405,284,'D82와 D83 중 하나만 켜짐',green),'J20 표시 전원과 선택한 경로의 LED');
 }
 function pins(n){
  const colors=[green,green,blue,rust,rust,blue,'#7654a4','#7654a4'];
  const groups=[[1,2],[3,6],[4,5],[7,8]];
  let s=r(-102,-62,204,108,9,'#324f59',ink,2)+r(-37,33,74,32,4,'#324f59',ink,2);
  for(let j=1;j<=8;j++){
   const x=(j-4.5)*24,on=n===4||[1,2,3,6].includes(j);
   s+=r(x-8,-49,16,33,3,on?'#f6c976':'#819095','none')+t(x,14,j,16,740,on?'white':'#a9b6bb');
  }
  return s+groups.map(([a,b],j)=>head(-87+j*58,92,n===2&&j>1?'×':a+'·'+b,colors[a-1],17)).join('');
 }
 function focus(key,...refs){
  const {w,h}=field.plan(key),s=Math.min(196/(w+12),153/(h+12));
  return cadImage(key,-w*s/2,-h*s/2,s)+refs.map(ref=>mark(key,-w*s/2,-h*s/2,s,ref)).join('');
 }
 function dial(name,sub,c=green){
  return r(-95,-52,190,108,12,'#e5eeeb','#8da7a8',2)+r(-84,-42,168,58,5,ink,'none')+
   head(0,-5,name,'#a5f0cb',22)+small(0,42,sub,c);
 }
 function monitor(type,amplitude=1){
  const lines=arr(4).map(j=>l('M-92 '+(-39+24*j)+'h184','#36525b',1)).join('');
  const a='M-90 28L-75 26L-65 30L-56 24L-50 27L-40 15L-31 28L-19 25L-14 22L-8 -32L0 27L12 29L28 25L42 17L53 26L67 25L78 31L90 27';
  const traces={
   pulse:l('M-90 26H-54V-30H-30V26H30V-30H54V26H90','#94f0ce',3.5),
   sine:l('M-90 0'+arr(120).map(i=>'L'+(-90+(i+1)*1.5)+' '+(-34*amplitude*Math.sin((i+1)*Math.PI/30))).join(''),'#9ceeca',3),
   peak:l(a,'#94f0ce',3),
   compare:l(a,'#94f0ce',3)+l('M-90 33L-72 29L-41 34L-31 25L-16 32L-8 -23L3 33L25 28L45 26L55 31L90 33','#ffbd73',2.5),
   limit:l(a,'#94f0ce',3)+l('M-90-30H90','#ffc58e',2.5,'stroke-dasharray="6 4"'),
   resonance:l('M-90 25Q-25 23 -10 -24Q0 -56 10 -24Q23 23 90 25','#94f0ce',3)+l('M-90 -18H-26Q-13-18 0 0T26 18H90','#ffbd73',2)
  };
  return r(-107,-66,214,132,10,'#d9e6e8','#8ca4a9',1.5)+r(-99,-57,198,112,5,ink,'none')+lines+traces[type]+t(0,49,'개념도',11,600,'#d6e2e4');
 }
 function paper(kind){
  return r(-59,-67,118,134,7,'white','#7b9ca3',2)+r(-26,-73,52,15,3,green,'none')+
   head(0,-30,kind,green,16)+[0,1,2].map(i=>l('M-19 '+(-5+i*23)+'h58','#adbec2',4)+l('M-44 '+(-5+i*23)+'l5 5 10-12',green,3)).join('');
 }
 function unplug(){
  return l('M-109 0H-64 M64 0H109',ink,7)+r(-71,-27,43,54,8,'#c3d6d8',ink,2)+
   l('M-28-14h19M-28 14h19',ink,6)+r(34,-29,42,58,8,'#c3d6d8',ink,2)+l('M-37 -46h-48l9-9m-9 9 9 9M35 -46h48l-9-9m9 9-9 9',rust,3)+cross(9,1);
 }
 const tool=(id,cancel=false)=>group(0,0,device(id,0,0,''),1.53)+(cancel?cross(53,-27):'');
 const checked=(id)=>tool(id)+seal(53,-28);
 function sequence(cells,linked){
  const count=cells.length,space=840/count;
  if(mobile.matches){
   return svg(380,count*118,cells.map(([art,label,caption,color=green],i)=>group(0,i*118,
    group(87,57,art,.62)+head(263,52,label,color,18)+small(263,79,caption)+
    (i?l('M25 0H355','#d7e4e4',1):''))).join(''),cells.map(a=>a[1]).join(', '));
  }
  const strip=cells.map(([art,title,caption,color=green],i)=>{
   const x=(i+.5)*space;
   return group(x,115,art)+head(x,238,title,color,20)+small(x,265,caption)+(i<count-1?
    (linked?arrow(x+space/2,115):l('M420 16V270','#c6d9db',1.4,'stroke-dasharray="4 6"')):'');
  }).join('');
  return svg(840,292,strip,cells.map(a=>a[1]+' '+a[2]).join(', '));
 }
 const flow=(...cells)=>sequence(cells,true);
 const pair=(a,b)=>sequence([a,b],false);
 const off=()=>[unplug(),'전원 · RF 차단','표시 전원과 USB도 분리',rust];
 const zero=()=>[dial('DC V','멀티미터'),'잔류 전압 확인','무부하 · 역급전 없음'];
 const load=()=>[checked('load'),'정격 50 Ω 하나','05 J2에 연결'];
 const form=(title,sub,kind='기록')=>[paper(kind),title,sub];
 const graph=(kind,title,sub)=>[monitor(kind),title,sub];
 const pcb=(id,title,sub,...refs)=>[focus(id,...refs),title,sub];
 const gauge=(a,b,c,d)=>[dial(a,b),c,d];
 const pict=(key,title,sub)=>[img(key,0,0,212),title,sub];
 const coilRef=()=>pcb('coil','J3.1 ↔ J3.2','대각선 32.56 mm','J3');
 const shutdown=()=>flow(off(),zero(),[unplug(),'케이블 분리','동축 · 통신 · 전원']);
 function pad(opt){
  const a=opt.pad==='A',left=a?'J1':'J3',right=a?'J2':'J4';
  const base=board('lpad',420,144,3.34),[x,y]=base.pt(left),[u,v]=base.pt(right);
  return svg(840,290,base.art+head(420,22,'07 · 경로 '+opt.pad)+
   head(99,126,'150 Ω',rust,26)+head(739,126,'50 Ω',green,26)+
   l(`M152 118H208V${y}H${x}`,rust,4)+l(`M${u} ${v}H632V118H686`,green,4)+
   dot(x,y,rust)+dot(u,v,green)+tag(277,y,left,rust,72)+tag(563,v,right,green,72)+
   small(420,280,'한 경로씩 · 반대쪽은 해당 임피던스로 종단'),'07 선택한 경로의 양쪽 단자와 기준 임피던스');
 }
 function coilPath(){
  const base=board('coil',420,147,3.9),[x,y]=base.pt('J1'),[u,v]=base.pt('J2');
  return svg(840,285,head(420,28,'09 · J3에 코일 한 개')+base.art+mark('coil',420-37.5*3.9,147-20*3.9,3.9,'J3')+
   head(63,y+6,'P1',green,23)+l(`M90 ${y}H${x}M${u} ${v}H750`,green,4)+tag(171,y,'J1',green,84)+tag(669,v,'J2',green,84)+
   head(777,v+6,'P2',green,23)+small(420,267,'양방향 보호 · 교정 확인 후 연결',rust),'두 포트, J1과 J2 사이의 J3 두 홀');
 }

 // The labels map in order to the checkboxes in #desk. Long limits remain on the print sheet.
 const guides={
  start:['시작 전에는 수신기와 PC를 분리하고 05 J2에 정격 50 Ω 부하를 씁니다.',[
   ['대상','측정할 대상을 고르세요','처음 조립했다면 05 보호판을 먼저 확인하고 수신 감도를 검증하세요.',()=>'', 'routes'],
   ['준비물','기판과 시험 부하를 준비하세요','01 한 장, 02 두 종류, 05 두 장, 07·08·09 각 한 장을 확인하세요.',()=>flow(pict('lisn','01 · 전원선','M2.4'),pict('isn4','02 · 이더넷','R1.2 · 2P / 4P'),pict('limiter','05A · 05B','M4.2 · 50 Ω 부하 준비'))],
   ['조립','손으로 조립한 곳을 확인하세요','01의 C14·C15는 각 5.6 pF입니다. 코일은 09에서 한 개씩 먼저 검사합니다.',()=>flow(pict('lisn','01 · L7~L10','코일 4개'),pict('isn4','02 · T1~T3','권선 · SW1 확인'),pcb('limiter','05 · SMA','J1과 J2 모두 확인','J1','J2'))],
   ['순서','보호 시험부터 기록까지 순서를 확인하세요','한 번에 한 조건만 바꾸고 시험 번호별로 기록하세요.',()=>flow(load(),graph('sine','감도 확인','검증한 경로만 수신'),form('판정 · 종료','조건별로 기록지 한 장'))]
  ]],
  safe:['초도에는 수신기와 PC를 분리하세요. 05 J2에는 독립 정격 50 Ω 시험 부하 하나만 연결합니다.',[
   ['전원 분리','모든 전원을 끄고 두 경로를 구분하세요','RF·센서·표시 전원·USB 분리 후 역급전과 방전을 확인하세요. 보호접지는 유지합니다.',o=>protection(o,true),'pairs'],
   ['종단','J2에 50 Ω 부하 하나만 연결하세요','단독·방전 상태의 J2 중심과 외피 사이는 약 52.1 Ω입니다. 50 Ω 입력을 병렬로 더하면 25 Ω입니다.',()=>flow(pcb('limiter','J1 입력 · J2 출력','중심은 신호, 외피는 접지','J1','J2'),load(),[tool('vna',true),'병렬 연결 금지','수신기 분리',rust])],
   ['출력 확인','J2의 잔류 신호와 발열을 따로 확인하세요','검증된 시험 경로에서만 확인하세요. 연속 전력으로 펄스 허용치를 추정하지 마세요.',()=>flow(load(),graph('pulse','정상 · 기동 · 종료','부하 급변도 따로 확인'),form('직류 · 전력 · 발열','펄스 피크 · 폭 · 반복률'))],
   ['접지','부하 전류가 우회하는지 확인하세요','01은 부동 출력 전원을 씁니다. 05는 센서 과전압을 막지 못합니다.',()=>flow(pcb('lisn','01 · NT1과 스트랩','J5 외피 귀환 확인','J5'),pcb('limiter','05 · 외피 연결','USB 접지 우회 확인','J1','J2'),[tool('sensor'),'센서 양단 전압','부하 급감 때 별도 확인'])],
   ['수신 보호','전환 중에는 시험 부하를 유지하세요','기동·종료·모드 변경 시 수신기를 분리합니다. 운전 변동까지 검증해야 수신할 수 있습니다.',()=>flow(load(),graph('pulse','펄스 허용치','연속 전력과 별도 검증'),[tool('vna',true),'SA 최대 −5 dBm','검증 전 연결 금지',rust])]
  ]],
  receive:['보호·감도 검증 전에는 시험 부하를 유지합니다. DUT 잡음 수신 중 RF 송신은 금지합니다.',[
   ['기준면','보드 출력과 보호판 뒤를 구분하세요','선·모드·케이블마다 삽입손실과 반사를 측정합니다. 보드 단독 기준은 J5 또는 J10입니다.',o=>protection(o,true),'pairs'],
   ['보정','같은 주파수에서 기준값과 수신값을 비교하세요','같은 단위로 맞춘 뒤 기준값에서 수신값을 뺍니다. 모드·방향·종단별로 저장하세요.',()=>flow(graph('sine','알려진 기준 전압','DUT 단자'),graph('sine','05 뒤 수신값','케이블 손실 포함'),form('기준값 − 수신값','주파수별 보정량','보정표'))],
   ['감도','바닥 잡음과 포화를 확인하세요','RBW와 검파 조건을 유지합니다. 포화가 의심되면 전원을 끄고 방전한 뒤 검증된 패드를 05 앞에 추가합니다.',()=>flow(graph('peak','배경과 피크','같은 설정으로 측정'),gauge('10 dB','검증된 패드','무전원에서 추가','05 J1 앞에 설치'),graph('compare','피크 변화 확인','실제 삽입손실과 대조'))],
   ['전환','부하 전환 경로를 먼저 설치하세요','무전원·방전 후 정격 전환기를 설치합니다. 안정 후 검증 범위에서만 SA를 선택하고 종료 전 부하로 복귀합니다.',()=>flow(pcb('limiter','05 J2','통전 중 탈착 금지','J2'),load(),[tool('vna'),'검증 후에만 SA','05A → P1 / 05B → P2'])],
   ['저장','배경과 정상 운전 결과를 나눠 저장하세요','PC 자체 잡음과 재연결 편차를 남깁니다. 기동·종료는 보호 시험으로 구분합니다.',()=>flow(graph('peak','배경','PC 자체 잡음 확인'),graph('compare','정상 운전','부하 · 통신량 고정'),form('원본과 편차','재연결 후 반복'))]
  ]],
  lisn:['허용 범위 확인 전 통전 금지. 양쪽 모두 한 조만 쓰고 병렬로 연결된 나머지 단자를 가리세요.',[
   ['전원선','전원을 분리하고 입력과 출력의 극성을 맞추세요','센서 연결 전 직결 기준과 모의 부하를 확인하세요. RF·모든 공급 차단과 방전 후 배선합니다. 센서 −를 섀시에 묶지 마세요.',supply,'feed'],
   ['점퍼','양쪽 링크를 같은 값으로 맞추세요','빨강 분리 → 회색 설정 → 빨강 장착 순서입니다. 표시 점퍼를 맞추고 덮개 두 개를 닫으세요.',()=>flow(pcb('lisn','JP1 · JP2','두 선 같은 값','JP1','JP2'),pcb('lisn','회색 · 빨강','JP3~JP6 확인','JP3','JP5'),pcb('lisn','출력 선택','J5 방향이 아래','J5')),'switch'],
   ['보호판','J5에서 05A를 거쳐 시험 부하로 연결하세요','J20은 1번 독립 +5 V, 2번 표시 귀환입니다. 허용된 조건에서 LED와 실제 설정을 대조합니다.',o=>protection(o)],
   ['두 선','같은 부하로 +선과 −선을 각각 저장하세요','보호·감도 검증 후에만 수신합니다. 선을 바꿀 때는 전원 차단과 방전부터 반복하세요. 극성은 그대로 둡니다.',()=>flow(graph('peak','+선 저장','센서 전압 · 전류 기록'),off(),graph('compare','−선 저장','같은 동작 조건'))],
   ['대역','인덕턴스에 맞는 대역만 판정하세요','50 µH의 30 MHz 초과는 실측한 구간만 참고합니다. CM·DM은 진단용입니다.',()=>pair(gauge('5 µH','개별 선','0.15~108 MHz','+선과 −선 따로'),gauge('50 µH','개별 선','0.15~30 MHz','+선과 −선 따로'))]
  ]],
  switch:['모든 공급과 RF를 끄고 방전을 확인하세요. LED나 도통음만으로 점퍼 상태를 판단하지 마세요.',[
   ['접점','양쪽 링크와 RF 점퍼를 맞추세요','J5를 아래로 둡니다. 빨강 분리 → 회색 설정 → 빨강 장착 후 표시 점퍼와 덮개 두 개를 확인하세요.',()=>svg(420,282,group(210,136,focus('lisn','JP1','JP2','JP5'),1.48)+small(210,269,'JP1 · JP2와 RF 선택기'), '01 링크와 선택기 위치'),'switchPins'],
   ['성능','표시와 실제 동작을 나눠 확인하세요','표시 전원 없이도 설정이 유지되어야 합니다. 50 µH의 위상 오차는 ±11.5° 이내입니다.',()=>flow(pcb('lisn','표시 전원 분리','설정 유지 확인','J20'),gauge('±20%','5 · 50 µH','임피던스 크기','완조립 후 검사'),gauge('≥ 40 dB','전원 차단량','두 설정 모두 확인','단독 J5 한도는 상세표'))]
  ]],
  isn:['PoE 금지. 전원 공급 여부가 불명확하면 연결하지 마세요. 보호 검증 전에는 두 PC 모두 분리합니다.',[
   ['직결','케이블의 실제 쌍 수를 확인하고 직결 기준을 남기세요','속도만으로 고르지 마세요. PC 보호 확인 후 센서와 비PoE 상대를 직결해 속도·시간·오류를 기록합니다.',o=>flow([tool('sensor'),'센서','같은 시험 대상'],[pins(o.pairs),o.pairs+'P · 사용 핀','미사용 쌍 종단 확인'],[tool('peer'),'비PoE 통신 상대','양방향 트래픽 고정']),'pairs'],
   ['케이블','센서는 J1, 통신 상대는 J5에 연결하세요','모든 공급과 RF를 끄고 방전을 확인하세요. J4·J8은 비우고 센서 실드를 섀시로 우회하지 마세요.',ethernet,'pairs'],
   ['보호판','SW1을 고르고 J10을 05B에 연결하세요','비실드는 DATA만 씁니다. 실드형은 DATA와 SHIELD를 따로 측정합니다. 주접점과 보호캡을 확인하세요.',o=>protection(o,false,true),'pairs'],
   ['표시','기판 실크와 선택한 LED를 대조하세요','독립 표시 전원을 연결합니다. D82와 D83 중 선택한 하나만 켜져야 합니다. 다르면 중단하세요.',o=>displayPower(o,o.shield),'shield'],
   ['비교','직결과 삽입 결과를 비교하세요','보호·감도 검증 후 같은 장비·케이블·통신량·시간으로 비교합니다. 경로 변경 전 모든 전원을 차단하고 방전합니다.',()=>flow([tool('peer'),'직결 기준','속도 유지 확인'],gauge('추가 0회','각 항목','CRC · 손실 · 재협상','하나라도 늘면 중단'),graph('peak','정상 통신 중','잡음 원본 저장'))]
  ]],
  cable:['모든 전원과 역급전을 차단하고 방전하세요. 센서 쪽 실드를 섀시나 보드 접지에 직접 연결하지 마세요.',[
   ['핀 번호','J1과 J5의 사용 핀을 확인하세요','그림은 핀 번호순입니다. 2P의 4·5·7·8번은 회로에 연결되지 않습니다.',o=>flow(pcb(rfKey(o.pairs),'J1 · 센서 쪽','RJ45','J1'),[pins(o.pairs),o.pairs+'P · 쌍 구성','양쪽 잭 동일'],pcb(rfKey(o.pairs),'J5 · 상대 쪽','RJ45','J5')),'pairs'],
   ['실드','RJ45 양쪽 외피를 별도 선으로 잇지 마세요','실드형은 외피 경로를 유지하세요. 비실드형은 DATA만 선택합니다.',o=>pair(pcb(rfKey(o.pairs),'J1 외피 → ES','센서 실드','J1'),pcb(rfKey(o.pairs),'J5 외피 → GND','보드 접지','J5')),'pairs'],
   ['보정표','DATA와 SHIELD는 따로 보정하세요','05B와 케이블까지 확인한 구간만 씁니다. 30 MHz를 넘는 값은 합격 판정에서 제외합니다.',()=>flow(form('쌍 수 · 조립별','DATA와 실드 구분','보정표'),pcb('limiter','05B와 케이블','실드 분배비 별도 확인','J1','J2'),gauge('0.15~30','MHz','검증 대역만 적용','상세 기준 확인'))]
  ]],
  osl:['J4의 8핀은 모두 J6 중심과 직결됩니다. 통신 장비·활선·PoE 연결 금지. 외부 전원 없이 사용하세요.',[
   ['접점','전원과 RF를 끄고 J1·J2를 대조하세요','J1.1은 J2 중심, J1.2는 외피입니다. 내장 기준은 한쪽만 쓰고 반대쪽은 비우세요.',()=>flow(off(),pcb('osl','J1 ↔ J2','터릿 절연선 2개','J1','J2'),zero())],
   ['기준 부하','J8~J10 중 최대 하나만 닫으세요','독립 키트로 케이블 끝을 교정합니다. 바꿀 때는 RF를 끄세요. J9 결과는 J7과 비교합니다.',()=>svg(420,268,group(210,120,focus('osl','J8','J9','J10'),1.55)+small(210,254,'왼쪽부터 J8 · J9 · J10'),'08 내장 기준 선택 위치'),'oslPins'],
   ['시험편','J4에는 전원 없는 분리 시험편만 연결하세요','J5를 닫으면 J4 실드가 접지됩니다. 2쌍은 미사용 핀이 분리된 검증 어댑터가 필요합니다.',()=>pair(pcb('osl','J4 · 분리 시험편','8핀 모두 J6 중심과 직결','J4','J6'),pcb('osl','J5 · 실드 선택','닫으면 접지에 연결','J5'))],
   ['3포트','구동하지 않는 두 포트를 모두 종단하세요','J11 구동 예시입니다. 두 출력 사이의 격리를 가정하지 마세요.',()=>flow(pcb('osl','J11 구동','세 포트 위치','J11','J12','J13'),[checked('load'),'J12 · 50 Ω','첫 번째 종단'],[checked('load'),'J13 · 50 Ω','두 번째 종단'])]
  ]],
  lpad:['전원 없는 시험편만 사용하세요. 변경 전 RF를 끄고 방전합니다. 송신 포트에 수신용 05를 쓰지 마세요.',[
   ['방향','150 Ω 쪽과 50 Ω 쪽을 구분하세요','08 기준 부하와 양방향 보호를 확인하고 구동 단자와 부하 단자를 기록하세요. 공통 접지 우회 시 중단하세요.',pad,'pad'],
   ['종단','반대쪽을 해당 임피던스로 종단하세요','150 Ω 쪽에서 보면 50 Ω 부하, 반대 방향은 150 Ω 부하입니다. A와 B는 각각 측정합니다.',()=>pair(pcb('lpad','A · J1 ↔ J2','150 Ω ↔ 50 Ω','J1','J2'),pcb('lpad','B · J3 ↔ J4','150 Ω ↔ 50 Ω','J3','J4'))],
   ['양방향','두 방향의 전달과 반사를 저장하세요','교정한 두 포트로 측정합니다. 50 Ω 원본과 150 Ω·50 Ω 기준 변환값을 따로 보관하세요.',()=>flow([tool('vna'),'양방향 교정','보호 경로 확인'],graph('sine','복소 전달과 반사','순방향 · 역방향'),form('원본과 변환값','방향별 오차 기록'))],
   ['재확인','보정에 쓰지 않은 시료로 대조하세요','재연결 편차를 확인하고 측정한 경로와 방향에 맞는 보정값만 적용하세요.',()=>flow(form('독립 시료','보정용과 구분','시료 번호'),graph('compare','재연결 비교','양방향 오차 확인'),form('경로 · 방향별','검증한 구간만 적용','보정표'))]
  ]],
  coil:['전원에서 분리한 코일만 사용합니다. 양방향 보호와 교정 확인 전 VNA 연결 금지. 05로 대체할 수 없습니다.',[
   ['빈 지그','빈 지그에서 J1과 J2 사이가 열려 있는지 확인하세요','전원과 RF를 끄고 방전합니다. 두 케이블과 양방향 보호 경로를 고정하세요.',()=>flow(off(),pcb('coil','J1 ↔ J2','두 중심 사이 개방','J1','J2'),[tool('vna'),'두 포트 교정','양방향 보호 확인'])],
   ['기준면','실제 J3 두 홀에서 기준을 잡으세요','TP5~9로 대체하지 마세요. 관통선 길이와 인덕턴스도 남깁니다.',()=>flow(coilRef(),form('개방 · 단락 · 부하','빈 지그 · 관통','기준값'),graph('compare','독립 시료','기준면 확인'))],
   ['장착','RF를 끄고 J3에 코일 한 개를 고정하세요','접점 부분만 노출합니다. 다리 길이·높이·방향을 유지하고 재장착 결과를 비교하세요.',coilPath],
   ['인덕턴스','공진 아래에서 여러 점을 비교하세요','코일 양단까지 보정한 복소 S21을 씁니다. dB 값을 직접 대입하지 마세요. 적용 조건과 식은 상세 절차에 있습니다.',()=>flow(coilRef(),graph('sine','복소 S21','지그 영향 제거'),gauge('2.25~2.75','µH','불확도 포함','안정 구간에서 비교'))],
   ['첫 공진','피크와 위상 전환을 함께 확인하세요','첫 공진 하한이 120 MHz 이상이어야 합니다. 지그 공진·누설과 구분되지 않으면 중단하세요.',()=>flow(graph('resonance','임피던스 피크','유도성 → 용량성'),gauge('≥ 120 MHz','첫 자기공진','불확도 포함','공진 하한 확인'),form('재장착 결과','조립 후 발열 별도 확인'))]
  ]],
  result:['포화·잡음 바닥·보정 누락은 재측정합니다. 사내 사전시험 결과로 인증 적합성을 선언하지 않습니다.',[
   ['원본','측정 원본과 적용 조건을 보존하세요','검파·RBW·평균·주파수와 한계선 조건을 맞춥니다. dBm 값을 dBµV에 바로 더하지 마세요.',()=>flow(graph('peak','수신 원본','단위와 자릿수 유지'),form('측정 설정','검파 · RBW · 평균'),form('기준면 확인','dBµV로 단위 일치','보정표'))],
   ['계산','보정값을 더한 뒤 한계선에서 빼세요','계산 예시입니다. 보정 범위 밖에서는 원본만 남기세요.',()=>flow(gauge('23 dBµV','수신값','원본','계산 예시'),gauge('+17 dB','보정량','보정 후 40 dBµV','23 + 17'),gauge('42 dBµV','한계선','여유 2 dB','42 − 40'))],
   ['오차','오차까지 포함해 한계선과 비교하세요','계산 예시에서 잔여 오차 1 dB와 반복 편차 1 dB를 더하면 경계에 닿으므로 재측정합니다.',()=>svg(840,270,rangeChart(),'여유와 경계, 초과의 예시')],
   ['반복','같은 조건으로 다시 측정하세요','전원·부하·통신량·케이블·보정을 유지하세요. 판정용과 추세용 구간을 구분합니다.',()=>flow(graph('peak','첫 측정','조건 고정'),graph('compare','반복 측정','편차 확인'),form('결론 · 중단 사유','시험 번호로 묶기'))]
  ]],
  end:['연기·과열·과전압·보호 이상 시 즉시 안전하게 전원을 차단하세요. 단자나 케이블부터 뽑지 마세요.',[
   ['정지','정상 종료 시 기록을 멈추고 시험 부하로 복귀하세요','수신 중이라면 미리 설치한 전환기를 씁니다. 이상 시 기록보다 안전한 전원 차단이 먼저입니다.',()=>flow(form('정상 종료 시','원본과 설정 저장'),graph('peak','기록 중지','전환기 사용'),load())],
   ['방전','모든 전원을 끄고 잔류 전압을 확인하세요','센서·표시 전원·USB와 역급전을 확인합니다. 동축과 지그의 정전기도 방전하세요.',()=>flow(off(),zero(),[tool('sensor'),'발열 확인','이상 장비는 사용 중지'])],
   ['분리','방전 후 케이블을 분리하세요','접점·보호캡·덮개·점퍼를 확인하고 이상이 있던 장비와 선에 표시하세요.',shutdown],
   ['재검증','기록과 원본의 시험 번호를 맞추세요','이상 원인을 해결한 뒤 영향을 받은 경로를 첫 연결 검증부터 다시 확인합니다.',()=>flow(form('시험 번호','사진 · 설정 · 원본'),form('보정표 대조','조건 변경 확인','보정표'),load())]
  ]]
 };
 function rangeChart(){
  return head(420,32,'판정 예시 · 실측 아님')+l('M85 112H775',rust,2,'stroke-dasharray="6 4"')+small(723,101,'한계선',rust)+
   [[187,144,197,'여유',green],[420,112,174,'재측정',rust],[653,49,88,'초과',rust]].map(([x,y,b,name,c])=>
    l(`M${x} ${y}V${b}M${x-26} ${y}h52M${x-26} ${b}h52`,c,4)+dot(x,(y+b)/2,c,8)+head(x,244,name,c,21)).join('');
 }

 const host=by('desk');
 let current='',at=0,active=null;
 const saved=new Map();
 const opts={
  pairs:['pairs',[[2,'2P'],[4,'4P']]],
  feed:['feed',[['terminal','나사 단자'],['banana','바나나 잭']]],
  pad:['pad',[['A','경로 A'],['B','경로 B']]],
  shield:['shield',[[0,'DATA'],[1,'실드형 · SHIELD']]]
 };
 function controls(k){
  if(!opts[k])return '';
  const [key,list]=opts[k];
  return `<div class="g-choice">${list.map(([v,name],i)=>`<button data-option="${k}" data-choice="${i}" aria-pressed="${state[key]===v}">${name}</button>`).join('')}</div>`;
 }
 const related={start:'safe',safe:'receive',receive:'record',switch:'lisn',cable:'isn',lpad:'osl',osl:'lpad',result:'record',end:'record'};
 function setup(sheet,key){
  const [warn,items]=guides[key];
  const inputs=[...sheet.querySelectorAll('.dsteps input')];
  if(inputs.length!==items.length)throw Error('R5 checklist '+key);
  const add=(tag,cl,markup='')=>{
   const e=document.createElement(tag);
   e.className='g-ui '+cl;
   e.innerHTML=markup;sheet.append(e);return e;
  };
  const target=related[key]||key;
  const nav=add('div','g-tabs',items.map(([name],i)=>`<button data-goto="${i}"><b>${i+1}</b><span>${name}</span></button>`).join(''));
  const top=add('div','g-head');
  const pic=add('div','g-art');
  const cap=add('div','g-cap');
  const moves=add('div','g-moves','<button data-move="-1">← 이전</button><button data-move="1">다음 단계 →</button>');
  const more=add('div','g-more',`<button aria-expanded="false" data-full>상세 절차 · 수치표 ＋</button><a href="${caseMenu.href(target)}">${caseMenu.title(target)} ↗</a>`);
  const stop=sheet.querySelector('.dstop');
  stop.insertAdjacentHTML('beforeend',`<span class="g-ui g-brief">${warn}</span>`);
  inputs.forEach(el=>el.setAttribute('aria-label',el.nextElementSibling.querySelector('b').textContent+' 읽음'));
  return {sheet,inputs,top,pic,cap,nav,moves,more,items};
 }
 function markRead(){
  if(!active)return;
  active.inputs.forEach((el,i)=>{
   const b=active.nav.children[i].querySelector('b');
   b.textContent=el.checked?'✓':i+1;
   b.classList.toggle('read',el.checked);
  });
 }
 function draw(){
  if(!active)return;
  const {sheet,inputs,top,pic,cap,nav,moves,items}=active;
  const [name,title,brief,figure,control]=items[at];
  const selector=control==='switchPins'||control==='oslPins';
  sheet.classList.toggle('g-panel',selector);
  sheet.classList.toggle('g-routes',control==='routes');
  for(let j=0;j<items.length;j++){
   inputs[j].parentElement.classList.toggle('g-now',j===at);
   nav.children[j].setAttribute('aria-current',j===at?'step':'false');
  }
  top.innerHTML=`<strong>${number(at+1)} / ${number(items.length)}</strong><h3 aria-live="polite">${title}</h3>${controls(control)}`;
  pic.innerHTML=figure(state);
  cap.innerHTML=`<span>${brief}</span>`;
  if(pic.querySelector('[data-contact]'))cap.insertAdjacentHTML('beforeend','<small>선을 눌러 양쪽 핀 확인</small>');
  if(pic.firstElementChild)cap.insertAdjacentHTML('beforeend','<button data-zoomstep>그림 확대</button>');
  moves.firstElementChild.disabled=at===0;
  moves.lastElementChild.textContent=at===items.length-1?'처음부터 ↺':'다음 →';
  markRead();
  lastUse='#guide/'+current+(at?'/'+(at+1):'');
  history.replaceState(null,'',lastUse);
  saved.set(current,at);
 }
 function jump(n){
  if(n<0||n>=active.items.length)return;
  at=n;draw();
  if(active.sheet.getBoundingClientRect().top < -20)active.sheet.scrollIntoView({block:'start'});
 }
 function open(key,ref){
  current=key;
  state.pairs=field.pairs;
  state.feed=field.feed;
  if(!guides[key]){
   active=null;
   history.replaceState(null,'','#guide/'+key);
   return;
  }
  const sheet=by('sheet-'+key);
  if(!sheet.visual){
   sheet.visual=setup(sheet,key);
  }
  active=sheet.visual;
  compact(true);
  at=ref===undefined?(saved.get(key)||0):Math.max(0,Math.min(active.items.length-1,parseInt(ref,10)-1||0));
  draw();
 }
 function contact(e){
  const el=e.target.closest('[data-contact]');
  if(!el||e.type==='keydown'&&!['Enter',' '].includes(e.key))return;
  e.preventDefault();
  const d=el.dataset;
  wiring.inspectStep(d.contact,d.pairs||4,d.feed||'terminal','load');
 }
 host.addEventListener('click',contact);
 host.addEventListener('keydown',contact);
 host.addEventListener('input',markRead);
 host.addEventListener('click',e=>{
  const b=e.target.closest('button');if(!active||!b)return;
  const {sheet,pic,top}=active,d=b.dataset;
  if('resetchecks' in d)markRead();
  if('goto' in d)jump(+d.goto);
  if('move' in d)jump((at+Number(d.move))%active.items.length);
  if('full' in d){
   compact(!sheet.classList.contains('g-compact'));
   if(sheet.getBoundingClientRect().top<0)sheet.scrollIntoView({block:'start'});
  }
  if('option' in d){
   const [key,options]=opts[d.option];
   state[key]=options[Number(d.choice)][0];
   if(key==='feed')field.feed=state.feed;
   if(key==='pairs'){field.pairs=state.pairs;caseMenu.select(current)}
   draw();top.querySelector('[aria-pressed=true]').focus({preventScroll:true});
  }
  if('zoomstep' in d){
   const z=by('dzoom'),pane=z.querySelector('.dpanel');
   pane.classList.remove('magnify');pane.innerHTML=pic.innerHTML;
   z.querySelector('[data-enlarge]').textContent='더 확대';z.showModal();pane.scrollTo(0,0);
  }
 });
 function compact(on){
  const {sheet,more}=active,b=more.querySelector('[data-full]');
  sheet.classList.toggle('g-compact',on);
  b.setAttribute('aria-expanded',!on);
  b.textContent=on?'상세 절차 · 수치표 ＋':'그림으로 돌아가기 ↑';
  if(on)sheet.append(more);
  else sheet.prepend(more);
 }
 mobile.addEventListener('change',()=>{if(!host.hidden&&by('uc').hidden&&active)draw()});
 function turn(n){
  if(!active||!active.sheet.classList.contains('g-compact'))return false;
  jump(at+n);return true;
 }
 function compactMap(opt,lan){
  const banana=opt.feed==='banana',p1=lan?'J1':banana?'J1':'J2',p2=lan?'J5':banana?'J3':'J4';
  const a=board(lan?rfKey(opt.pairs):'lisn',215,187,lan?1.04:1),[x,y]=a.pt(p1),[u,v]=a.pt(p2),c=lan?blue:rust;
  const start=lan?[97,64]:[98,66],end=lan?[346,315]:[341,316];
  return svg(420,383,a.art+device(lan?'sensor':'psu',55,lan?74:64,lan?'센서':'전원 끔')+
    device(lan?'peer':'sensor',373,316,'',lan?'비PoE 상대':'센서')+
    trace(lan?6:1,[start,[x,64],[x,y]],lan?151:157,64,(lan?'센서':'전원')+' → '+p1,c,opt,109)+
    trace(lan?7:2,[[u,v],[u,316],end],lan?269:292,316,p2+' → '+(lan?'상대':'센서'),c,opt,107)+
    head(329,32,lan?'02 · '+opt.pairs+'P':'01 · LISN',ink,18)+
    small(323,60,lan?'J4 · J8 비움':'1번 + / 2번 −',c)+small(98,356,lan?'RJ45 · PoE 금지':banana?'빨강 + / 검정 −':'J2 왼쪽 + / J4 위 +',c),'입력과 출력 위치');
 }
 function indicator(o){
  const a=board('lisn',354,157,1.28),[x,y]=a.pt('J20');
  return a.art+device('led',80,131,'독립 표시 전원')+
   trace(5,[[50,148],[50,y],[x,y]],161,y,'J20',green,o,78)+
   head(111,257,'1번 +5 V',green,18)+head(111,284,'2번 표시 귀환',ink,17)+
   head(280,332,'선을 눌러 핀 확인 · LED는 방전 표시가 아닙니다',rust,17);
 }
 function lanChoice(n,sh){
  return head(280,36,'02 ISN · '+n+'P',ink,22)+group(160,168,pins(n),1.15)+
   head(160,304,n===2?'1·2 / 3·6만 사용':'1~8번 사용',blue,18)+
   head(405,93,'SW1',green,21)+
   ['DATA','SHIELD'].map((name,i)=>{
    const y=144+66*i,c=i===sh?green:muted;
    return r(324,y-25,165,50,7,i===sh?'#e0f3eb':'white',c)+dot(349,y,i===sh?green:'#bfcbce',9)+head(421,y+6,name,c,19);
   }).join('')+head(405,282,sh?'D83 켜짐':'D82 켜짐',green,19)+small(405,311,'주접점 확인 후 캡 장착');
 }
 function linkDiagram(ohm,ch){
  const single=ch<2,offset=ch%2===0?1:0,base=single?'JP5':'JP6';
  const rows=[113,171,229],x=n=>175+52*n;
  let art=head(280,32,'01 · '+ohm+' µH　/　'+['+선','−선','CM','DM'][ch],ink,23)+
   head(280,72,'JP1·2　'+(ohm===5?'위 접점 장착　·　JP10 / JP12':'아래 구멍 보관　·　JP11 / JP13'),green,18);
  for(const n of [0,2]){
   const y=rows[single?1:2];
   art+=l(`M${x(n+offset)} ${y}h52`,'#c65336',36);
   if(!single)art+=l(`M${x(n+1)} 113V171`,muted,36);
  }
  for(let j=0;j<3;j++){
   art+=head(90,rows[j]+6,'JP'+(j+4),ink,18);
   for(let i=0;i<(j?5:2);i++){
    const px=x(j?i:i*2+1);
    art+=`<circle cx="${px}" cy="${rows[j]}" r="13" fill="white" stroke="#80949a"/>`+head(px,rows[j]+6,''+(i+1),ink,16);
   }
  }
  return art+head(280,280,single?'회색 2개 → JP3 보관　·　JP14':'회색 JP4.1 ↔ JP5.2 / JP4.2 ↔ JP5.4　·　JP15',muted,17)+
   head(280,317,'빨강 '+base+' '+(offset?'2–3, 4–5':'1–2, 3–4')+'　·　'+(single?'JP16':'JP17')+' '+(offset?'2–3':'1–2'),rust,19);
 }
 function walk(key,n,opt){
  const o={feed:opt.lp?'banana':'terminal',pairs:opt.n};
  if(key==='lisn'&&n===2)return supply(o);
  if(key==='lisn'&&n===4||key==='isn'&&n===6)return protection(o,false,key==='isn');
  if(key==='isn'&&n===2)return ethernet(o);
  if(key==='isn'&&n===4)return displayPower(o,opt.sh);
  return '';
 }
 function sheetFor(key,n,label){
  const common={'보호':'safe/1','시험 부하':'safe/2','수신':'receive/4','비교':'result/3','반복 확인':'result/4'};
  const steps={
   lisn:{0:'lisn/2',1:'switch/2',2:'lisn/1',11:'lisn/5'},
   isn:{0:'cable/1',1:'isn/1',2:'isn/2',3:'cable/2',4:'isn/4',8:'isn/5',9:'cable/3'},
   coil:['coil/1','coil/3','coil/2','coil/3','coil/1','coil/3','coil/4','coil/5','coil/5','end/3']
  };
  const mode=['+선','−선','CM','DM'].includes(label)?(label.endsWith('선')?'lisn/4':'switch/1'):'';
  return '#guide/'+(common[label]||mode||steps[key]?.[n]||(key==='isn'?'cable/3':key));
 }
 function shortHint(key,n,label,m){
  const shared={
   '보호':'초도에는 수신기와 PC를 분리하세요. 정전기 방전 후 정격 50 Ω 시험 부하만 씁니다.',
   '시험 부하':'전원·RF 차단과 방전 확인 후 연결하세요. 05 J2는 시험 부하 하나로 끝냅니다.',
   '수신':'보호·감도·접지 검증 전에는 시험 부하만 사용하세요. 통전 중 동축을 빼지 마세요.',
   '직결':'PC 보호 확인 후 비PoE로 직결합니다. 속도·오류·손실·재협상을 기록하세요.',
   '랜선':'직결 시험 후 전원 차단과 방전을 확인합니다. 비PoE 전용이며 J4·J8은 비웁니다.',
   '통신':'직결 때와 같은 속도로 CRC 오류·패킷 손실·재협상은 각각 추가 0회여야 합니다.',
   '측정':'05B와 케이블까지 보정한 0.15~30 MHz만 판정합니다. 변경 전 전원을 끄고 방전하세요.',
   '비교':'개별 선은 주파수별로 보정합니다. CM·DM은 분리도를 확인한 구간에서만 진단에 씁니다.',
   '대역':'판정 대역 밖은 참고용입니다. 종료할 때는 전원을 끄고 방전을 확인합니다.',
   '반복 확인':'같은 조건으로 반복합니다. 바닥 잡음과 구별되지 않으면 재측정하세요. 종료 전 전원 차단·방전.',
   '상대편 차단':'세 주파수에서 각각 대조하세요. 기준에 미달한 경로는 판정에 쓰지 않습니다.',
   '목표':'비실드 기준입니다. 실드형은 별도 검증하며 30 MHz 초과는 판정에서 제외합니다.',
   '실드 기준':'실드 분배비를 따로 측정하고 센서 실드가 섀시로 우회하지 않는지 확인하세요.',
   '피복':'감긴 부분의 피복은 유지하고 두 접점에서만 도체가 드러나게 합니다.',
   '간격':'가로 26.65 mm, 세로 18.70 mm입니다. 리드와 권선을 변형하지 마세요.',
   '접점':'두 홀에 넣은 뒤 접촉 저항과 재장착 편차를 확인하세요.',
   '빈 지그':'양방향 보호와 교정을 확인합니다. 기준면은 TP5~9가 아니라 J3입니다.',
   '장착':'RF를 끄고 분리한 코일 하나만 고정합니다. 양방향 보호와 교정이 먼저입니다.',
   '인덕턴스':'지그·접점까지 보정한 안정 구간에서 2.25~2.75 µH인지 확인합니다.',
   '공진':'첫 피크와 위상 전환을 함께 확인하세요. 지그 공진이나 누설과 겹치면 재측정합니다.',
   '재장착':'같은 자세와 리드 길이로 반복하세요. 결과가 달라지면 접점부터 확인합니다.'
  };
  if(key==='lisn'){
   if(n===0)return '전원·센서 분리와 방전 확인 후 빨강 분리 → 회색 설정 → 빨강 장착 순으로 맞추고 덮개를 닫으세요.';
   if(n===1)return '독립 5 V로 항목별 LED 한 개와 실크를 대조하세요. 주접점은 따로 확인하고 다르면 중단합니다.';
   if(n===2)return '모든 공급을 끄고 방전을 확인하세요. 한 조만 쓰고 남은 병렬 단자를 가리세요. 센서 −는 섀시와 분리합니다.';
   if(n>=6&&n<=9)return (n===6?'보호·감도 검증을 마친 뒤에만 측정하세요.':'모든 공급·RF 차단 후 역급전과 방전을 확인하고 선택기만 바꾸세요.')+' 전원 극성은 그대로 둡니다.';
  }
  if(key==='isn'){
   if(!n)return 'PoE 금지. 전원과 케이블을 분리하고 방전한 뒤 SW1 주접점을 확인하고 보호캡을 씌우세요.';
   if(n===4)return '독립 5 V에서 D81과 '+(m.sh?'D83':'D82')+'을 확인합니다. 설정 변경 전 표시 전원도 끄고 방전하세요.';
  }
  return shared[label];
 }
 function injection(i,lisn,rx,uv,dbm){
  if(i===1)return flow(off(),zero(),lisn?[unplug(),'임시 링크 1개','통전 전 제거 표찰',rust]:
   [resistors(),'100 Ω × 5','직렬 1개 · 병렬 4개']);
  if(i===2)return flow([tool('vna'),'2포트 교정','50 Ω 케이블 끝 기준'],form('개방 · 단락 · 부하','관통 포함','독립 키트'),
   lisn?[dial('1 MHz','시작 주파수'),'도통 · 절연 확인','피그테일은 짧게']:[resistors(),'직렬 100 Ω · 병렬 25 Ω','실측값과 핀 번호 확인']);
  if(i===4)return flow(...[.1,Math.sqrt(.1),1].map((level,j)=>
   [monitor('sine',level),['−40','−30','−20'][j]+' dBm',['0.1','1','10'][j]+' µW']));
  if(i===5)return pair(gauge('−40 dBm','가용 전력',dbm.toFixed(2)+' dBm','소스 기준 → '+rx+' 뒤'),
   gauge('1 mV RMS','DUT 단자',uv.toFixed(1)+' µV RMS','단자 기준 → '+rx+' 뒤'));
  if(i===6)return flow(graph('compare','재연결 3회','RF 끔 · 켬 비교'),form('같은 시험 번호','원본 · 사진 · 보정표'),
   [unplug(),lisn?'J2 링크 제거':'시험선 분리',lisn?'통전 전 단락 해제 확인':'통신선과 구분해 보관',rust]);
  return '';
 }
 function resistors(){
  const resistor=(x,y)=>group(x,y,l('M-35 0H35',ink,2)+r(-25,-9,50,18,4,'#f8e6cd',rust,1.5)+head(0,4,'100 Ω',ink,12));
  return resistor(-60,0)+l('M24 -51V51M94 -51V51',ink,2)+[-51,-17,17,51].map(y=>resistor(59,y)).join('');
 }
 return {open,turn,contact,walk,sheetFor,linkDiagram,indicator,lanChoice,shortHint,injection};
})();

// One entry per task. Older links into the printable sheets keep their step numbers.
const caseMenu=(()=>{
 const groups=[
  ['시험 준비','M5 4h14v17H5zM9 2h6v4H9zM8 13l3 3 5-6',[
   ['start','준비물과 시험 순서'],['safe','05 보호판 첫 연결'],['receive','수신 감도와 보정']]],
  ['01 LISN · 전원선','M9 3v5m6-5v5M6 8h12v3a6 6 0 0 1-12 0zM12 17v4',[
   ['lisn','전원선 잡음 측정'],['inject-lisn','전원선 신호 주입'],['switch','점퍼와 표시 확인']]],
  ['02 ISN · 이더넷','M3 5h18v12h-5v3H8v-3H3zM8 8v4m4-4v4m4-4v4',[
   ['isn','이더넷 잡음 측정'],['inject-isn','이더넷 신호 주입'],['cable','RJ45 핀과 실드']]],
  ['보정 지그','M2 12h4l3-7 6 14 3-7h4',[
   ['lpad','07 임피던스 변환'],['osl','08 기준 부하 확인'],['coil','09 공심 코일 검사']]],
  ['판정과 정리','M5 3h11l4 4v14H5zM9 9h4m-4 4h7m-7 4h5',[
   ['result','결과 판정과 재검사'],['end','이상 대응과 종료'],['record','시험 기록지']]]
 ];
 const list=by('case-list'),selectBox=by('case-select'),links=new Map(),names=new Map();
 const walks=['lisn','isn','coil'];
 function href(key){
  if(key==='inject-isn')return '#verify/isn/1/'+field.pairs+'d';
  if(key==='inject-lisn')return '#verify/lisn/1/5p';
  return walks.includes(key)?'#use/'+key+'/1':'#guide/'+key+'/1';
 }
 for(const [label,path,items] of groups){
  const block=document.createElement('div'),options=document.createElement('optgroup');
  block.innerHTML=`<h2><svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="${path}"/></svg>${label}</h2>`;
  options.label=label;
  for(const [key,name] of items){
   const a=document.createElement('a');
   names.set(key,name);links.set(key,a);
   a.dataset.case=key;a.textContent=name;a.href=href(key);
   block.append(a);options.append(new Option(name,key));
  }
  list.append(block);selectBox.append(options);
 }
 selectBox.onchange=()=>location.hash=href(selectBox.value);
 function select(key){
  const current=links.get(key);
  if(!current)return;
  links.get('inject-isn').href=href('inject-isn');
  list.querySelector('[aria-current]')?.removeAttribute('aria-current');
  current.setAttribute('aria-current','page');
  selectBox.value=key;
 }
 // Reuse the printable sheet for the current figure, including its original inputs and zoom controls.
 const host=by('desk');
 for(const a of host.querySelectorAll('.droutes a,.dmore a')){
  const key=a.hash.split('/')[1];
  if(walks.includes(key))a.href=href(key);
 }
 let expanded=null;
 function closeNotes(){
  if(!expanded)return;
  expanded.setAttribute('aria-expanded','false');
  expanded.textContent='상세 절차 · 수치표 ＋';
  expanded=null;
  host.hidden=true;host.classList.remove('case-notes');
  document.body.classList.remove('r5book');
 }
 function notes(b){
  if(expanded){closeNotes();return}
  const [,key,n]=b.dataset.sheet.split('/');
  desk.open(key);
  const sheet=by('sheet-'+key);
  sheet.classList.remove('g-compact');
  sheet.querySelectorAll('.dsteps label').forEach((el,i)=>el.classList.toggle('g-now',i===Number(n||1)-1));
  host.classList.add('case-notes');host.hidden=false;
  document.body.classList.add('r5book');
  expanded=b;b.setAttribute('aria-expanded','true');b.textContent='상세 절차 접기 −';
  b.scrollIntoView({block:'start'});
 }
 return {title:key=>names.get(key),href,select,notes,closeNotes};
})();
