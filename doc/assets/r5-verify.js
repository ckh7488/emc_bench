// Offline copy of data/known-signal-expected.csv, checked row by row by test/check_ui.py.
// MHz, receiver µV at 1 mV DUT, receiver dBm and DUT mV at −40 dBm available source.
const verification=(()=>{
 const reference={"5uH_+": [[0.15, 139.5, -71.487295, 0.427117], [1.0, 142.301, -58.913624, 1.780725], [1.5, 142.338, -57.918182, 1.996429], [10.0, 142.438, -56.930936, 2.235171], [30.0, 143.004, -56.918011, 2.229644], [50.0, 144.031, -56.936427, 2.209063], [80.0, 145.947, -56.938996, 2.179417], [108.0, 147.689, -56.8918, 2.165443]], "5uH_-": [[0.15, 139.226, -71.40915, 0.431825], [1.0, 142.022, -58.913999, 1.784139], [1.5, 142.061, -57.912594, 2.00162], [10.0, 142.189, -56.930153, 2.239294], [30.0, 142.993, -56.918094, 2.229797], [50.0, 144.492, -56.938429, 2.201499], [80.0, 147.471, -56.945591, 2.155253], [108.0, 151.111, -56.906381, 2.112851]], "50uH_+": [[0.15, 139.626, -57.966078, 2.024013], [1.0, 142.424, -57.1981, 2.167687], [1.5, 142.462, -57.189453, 2.169269], [10.0, 142.556, -57.28459, 2.144227], [30.0, 142.974, -57.009523, 2.206738]], "50uH_-": [[0.15, 139.601, -57.960804, 2.025609], [1.0, 142.399, -57.197946, 2.168108], [1.5, 142.437, -57.18929, 2.169683], [10.0, 142.545, -57.288727, 2.143361], [30.0, 142.895, -57.007896, 2.208381]], "2P_DATA": [[0.15, 50.235, -65.918232, 2.252005], [1.0, 50.704, -65.902308, 2.235244], [1.5, 50.713, -65.90204, 2.234924], [10.0, 50.93, -65.896455, 2.226836], [30.0, 52.38, -65.850552, 2.176664]], "4P_DATA": [[0.15, 50.531, -65.905969, 2.241979], [1.0, 50.728, -65.907922, 2.232753], [1.5, 50.734, -65.907954, 2.232481], [10.0, 51.004, -65.908197, 2.220601], [30.0, 52.902, -65.897281, 2.143614]], "SHIELD_reference": [[0.15, 51.684, -65.677075, 2.250501], [1.0, 52.188, -65.655924, 2.234184], [1.5, 52.194, -65.655739, 2.233953], [10.0, 52.196, -65.662344, 2.232197], [30.0, 52.165, -65.717775, 2.219299]]};
 const {vtext,box,path,sub}=wiring;
 const host=by('verify'), modal=by('wire-modal');
 const narrow=matchMedia('(max-width:620px)');
 narrow.addEventListener('change',()=>{if(!host.hidden)draw()});
 const steps=['준비','교정','결선','신호 입력','예상값','기록·종료'];
 let mode='lisn',step=1,choice='5p',freq=1,lines=[];
 const url=(n=step,m=mode,c=choice)=>`#verify/${m}/${n}/${c}`;
 const link=(href,name,active=false)=>`<a href="${href}" aria-current="${active}">${name}</a>`;
 const boardEnd=(id,ref)=>wiring.end({id,ref});
 const external=(name,detail,type)=>`<div class="wire-end"><h3>${name}</h3><div class="vplug">${plug(type,100)}</div><p>${detail}</p></div>`;
 const vna=port=>external('LibreVNA · '+port,port==='P1'?'SMA 송신 · 지그 입력':'SMA · VNA 양방향 / SA 수신','SMA');
 function details(n){
  const [name,a,b,rows,note]=lines[n];
  by('wire-detail').innerHTML=`<h2>V${n+1} · ${name}</h2><div class="wire-ends">${a}${b}</div>
   <table><thead><tr><th>구분</th><th>한쪽 단자</th><th>반대쪽 단자</th></tr></thead>
   <tbody>${rows.map(r=>'<tr>'+r.map(c=>'<td>'+html(c)+'</td>').join('')+'</tr>').join('')}</tbody></table>
   <p class="wire-note">${note}</p>`;
  modal.showModal();modal.scrollTop=0;
 }
 function diagram(lisn,pairs,shield,pins,selected,rx,rf){
  const id=lisn?'01':'02-'+pairs+'P',key=SNAP.B[id].key;
  const k=lisn?1.55:1.4, x=lisn?323:492-field.plan(key).w*k/2, y=86;
  const point=ref=>{const [a,b]=connectorPoint(key,ref);return [x+a*k,y+b*k]};
  const [ix,iy]=point(lisn?selected:'J1'),[ox,oy]=point(rf),[tx,ty]=point(lisn?'J2':'J5');
  const board=ref=>boardEnd(id,ref);
  const subject=lisn?'01 · LISN':'02 · ISN '+pairs+'P';
  const out=rf,orange='#ac4816',blue='#276294',green='#087665';
  lines=[
   ['신호 입력',vna('P1'),board(lisn?'J4':'J1'),
    [['중심','P1 중심'+(lisn?'':' → 100 Ω 직렬'),lisn?'01 '+selected:shield?'J1 금속 실드':'J1 핀 '+pins+' 묶음'],
     ['귀환','P1 외피',lisn?'기준판 · J5 외피 · J2.2':'기준판 · J10 외피']],
    lisn?'J4.2를 접지하지 마세요. 선택하지 않은 J4 단자는 외부 개방합니다.':
     shield?'DATA 케이블을 모두 빼고 J1 금속 실드만 연결합니다. 실드를 기준판에 직결하지 마세요.':
     '시험용 UTP만 사용합니다. '+(pairs===2?'4·5·7·8번은 각각 절연합니다. ':'')+'묶은 신호 핀을 접지하거나 실드에 연결하지 마세요.'],
   lisn?['무전원 임시 링크',board('J2'),external('표찰이 있는 임시 링크','전원 공급기와 시험 대상을 분리하고 방전 확인','나사 단자'),
    [['단락','J2.1 · 전원 +','J2.2 · 전원 −'],['귀환','J2.2','기준판 · J5 외피 · P1 외피']],
    '링크 설치 중에는 전원 연결 금지. 통전 전에 링크를 제거하고 멀티미터로 단락이 풀렸는지 확인하세요.']:
   ['상대편 종단',board('J5'),external(shield?'외부 개방':'공통 모드 25 Ω',shield?'두 DATA 시험선을 모두 제거':'100 Ω 4개 병렬 · 반대쪽은 기준판','RJ45'),
    shield?[['개방','J5 전체','연결 없음'],['개방','J1 데이터 핀 1~8','연결 없음']]:
    [['한 묶음','J5 핀 '+pins,'100 Ω 4개 병렬의 한쪽'],['귀환','병렬 저항의 다른 쪽','기준판 · J10 외피']],
    shield?'SW1은 SHIELD에 둡니다. 금속 실드에만 직렬 저항을 통해 신호를 넣습니다.':
    (pairs===2?'4·5·7·8번은 각각 절연합니다. ':'')+'한 묶음에 25 Ω 하나를 씁니다. 쌍마다 달지 마세요.'],
   ['보호판 입력',board(rf),boardEnd(rx,'J1'),
    [['SMA 중심',id+' '+out+'.1',rx+' J1.1'],['외피',id+' '+out+'.2',rx+' J1.2']],
    '05 방향을 확인하고 중간 동축의 손실을 기록합니다.'],
   ['수신',boardEnd(rx,'J2'),vna('P2'),
    [['SMA 중심',rx+' J2.1','P2 중심'],['외피',rx+' J2.2','P2 외피']],
    '부록 A의 분리·방전된 VNA 시험에서만 P1·P2 교대 송신을 씁니다. 포트별 최대 −20 dBm입니다. 외부 기준 신호를 받을 때는 SA 전용·TG 끔입니다. 병렬 종단 금지.']
  ];
  function trace(i,d,color,caption,cx,cy,width,px,py){
   const attrs=`class="vtrace" role="button" aria-label="V${i+1} ${lines[i][0]}" tabindex="0" data-vline="${i}"`;
   return `<g ${attrs}>${path(d,'white',8)}${path(d,color,4,i===1&&shield?'stroke-dasharray="5 7"':'')}
    ${path(d,'transparent',23)}<circle cx="${px}" cy="${py}" r="6" stroke="white" stroke-width="2.5" fill="${color}"/>
    ${box(cx-width/2,cy-16,width,32,7,'#fff',color,1.3)}${vtext(cx,cy+6,caption,17,700,color)}</g>`;
  }
  const tests=lisn?'J2.1 ↔ J2.2':shield?'J5 개방':'J5 · 25 Ω';
  const sw=lisn?'임시 링크 · 통전 금지':shield?'DATA 선 제거':'100 Ω × 4 병렬 → 기준판';
  const tx2=lisn?tx:tx-24,ty2=lisn?ty:ty+41;
  const tag=lisn?selected:shield?'J1 실드':'J1 · '+pins;
  if(narrow.matches){
   const pcb=(k,ref)=>{
    const {w,h}=field.plan(k),s=Math.min(77/(w+10),83/(h+10));
    const u=-w*s/2,v=-h*s/2;
    const [cx,cy]=connectorPoint(k,ref);
    return cadImage(k,u,v,s)+markPoint(u+cx*s,v+cy*s,5);
   };
   const endcap=lisn?path('M-21 15V-12H21V15',blue,5)+vtext(0,38,'링크',14,700,blue):
    shield?vtext(0,7,'개방',16,700,blue):box(-39,-21,78,42,6,'#eff6ff',blue)+vtext(0,6,'25 Ω',16,700,blue);
   const dev=port=>`<g transform="scale(.81)">${wiring.equipment('vna',0,0,'')}</g>`+
    vtext(port==='P1'?-27:27,39,port,15,740,port==='P1'?orange:green);
   const blocks=[
    [dev('P1'),pcb(key,lisn?selected:'J1'),orange,'P1 → '+tag,lisn?'중심선 · 반대 선 개방':'100 Ω 1개 직렬'],
    [pcb(key,lisn?'J2':'J5'),endcap,blue,tests,lisn?'방전 후에만 단락':shield?'DATA 선 모두 제거':'100 Ω 4개 병렬 → 기준판'],
    [pcb(key,rf),pcb('limiter','J1'),green,rf+' → '+rx+' J1','SMA 동축'],
    [pcb('limiter','J2'),dev('P2'),green,rx+' J2 → P2','내장 50 Ω · 병렬 금지']
   ];
   return `<svg viewBox="0 0 404 460" role="group" class="v-stack" aria-label="${subject} 신호 주입 결선">`+
    blocks.map(([left,right,c,label,note],j)=>`<g transform="translate(0 ${58+114*j})">
     <g transform="translate(51 0)">${left}</g><g transform="translate(353 0)">${right}</g>
     <g role="button" class="vtrace" tabindex="0" data-vline="${j}" aria-label="V${j+1} ${label}">
      ${box(2,-54,400,109,8,'transparent','transparent')}${path('M92 0H312',c,3,shield&&j===1?'stroke-dasharray="4 6"':'')}
      ${box(105,-18,194,36,6,'white',c,1.4)}${vtext(202,6,'V'+(j+1)+'  '+label,16,720,c)}
     </g>${vtext(202,40,note,14,600,c)}</g>`).join('')+'</svg>';
  }
  return `<svg viewBox="0 0 1020 486" class="network" role="group" aria-label="${subject} 신호 주입 배선">
   <a href="#b/${id}">${cadImage(key,x,y,k)}${vtext(492,28,subject,20,750,green)}</a>
   <a href="#b/${rx}">${cadImage('limiter',826,191,3)}${vtext(884,99,rx+' · 수신 보호',19,750,green)}</a>
   ${wiring.equipment('vna',128,207,'LibreVNA 1대')}
   ${vtext(73,189,'P1',17,700,orange,'end')+vtext(182,246,'P2',17,700,green,'start')}
   ${trace(0,`M95 214 H43 V57 H${ix} V${iy}`,orange,lisn?'V1   P1 → '+tag:'V1   P1 → 100 Ω → '+tag,243,57,lisn?183:320,ix,iy)}
   ${vtext(175,102,lisn?'피그테일 중심선':shield?'직렬 1개 · 실드에만 주입':'직렬 1개 · UTP 공통 모드',16,550,sub)}
   ${trace(1,`M${tx} ${ty} V${ty2} H${tx2} L266 349 H55`,blue,'V2   '+tests,174,349,201,tx,ty)}
   ${shield?'':path('M55 349 V366 M43 366 H67 M47 372 H63 M51 378 H59',blue,2.8)}
   ${vtext(172,393,sw,17,640,blue)}
   ${trace(2,lisn?`M${ox} ${oy} V418 H761 V138 H883 V191`:`M${ox} ${oy} H883 V191`,green,'V3   '+rf+' → J1',lisn?743:726,lisn?138:oy,167,ox,oy)}
   ${trace(3,'M883 305 V455 H26 V272 H161 V214',green,'V4   J2 → P2',749,455,165,883,305)}
   ${vtext(911,172,'J1',16,700,green,'start')+vtext(911,340,'J2',16,700,green,'start')}
   ${vtext(278,448,'P2 내장 50 Ω',16,700,green)}
   </svg>`;
 }
 function draw(){
  const lisn=mode==='lisn',pairs=Number(choice[0]),shield=choice.endsWith('s'),plus=choice.endsWith('p');
  const low=choice.startsWith('5')&&!choice.startsWith('50'),selected=plus?'J4.1':'J4.2';
  const rx=lisn?'05A':'05B',rf=lisn?'J5':'J10',pins=pairs===2?'1·2·3·6':'1~8';
  const key=lisn?(low?'5':'50')+'uH_'+(plus?'+':'-'):shield?'SHIELD_reference':pairs+'P_DATA';
  const points=reference[key];
  if(!points.some(p=>p[0]===freq))freq=1;
  const [mhz,uv,dbm,mv]=points.find(p=>p[0]===freq);
  const modes=lisn?{'5p':'5 µH +','5m':'5 µH −','50p':'50 µH +','50m':'50 µH −'}:
                    {'2d':'2P DATA','4d':'4P DATA','2s':'2P SHIELD','4s':'4P SHIELD'};
  const warning=lisn?'J2 임시 링크가 있는 동안 전원 연결 금지. 통전 전 링크를 제거하고 단락 해제를 확인합니다.':
    'PC·센서·스위치·PoE를 분리합니다. 시험용으로 핀을 묶은 케이블을 통신에 사용하지 마세요.';
  const selection=lisn?`<b>${selected}에 P1 중심</b>을 연결하고 다른 선은 개방합니다. P1 외피는 기준판·J5 외피·J2.2에 연결합니다. J4.2 접지 금지.`:
   shield?'DATA용 시험선을 두 개 모두 뺍니다. P1 중심에서 100 Ω을 거쳐 <b>J1 금속 실드</b>에만 연결합니다. J5와 데이터 핀은 개방합니다.':
    `P1 중심에서 100 Ω을 거쳐 <b>J1의 ${pins}번</b>을 한데 묶습니다. J5도 같은 핀을 묶고 <b>100 Ω 4개 병렬</b>로 기준판에 연결합니다. ${pairs===2?'4·5·7·8번은 각각 절연합니다.':''}`;
  const settings=lisn?`JP5 ${plus?'2–3, 4–5':'1–2, 3–4'} · JP14 연결 · JP16 ${plus?'2–3':'1–2'}. 회색 점퍼는 JP3에 보관합니다. JP1·2 모두 ${low?'위 접점에 끼우고 JP10·12를 연결합니다.':'절연 보관 구멍에 옮기고 JP11·13을 연결합니다.'}`:
    `SW1을 <b>${shield?'SHIELD':'DATA'}</b>로 맞추고 J4·J8·J20은 비웁니다. P1 외피는 J10 외피와 기준판에 연결합니다. ${shield?'금속 실드를 기준판에 직결하지 마세요.':'데이터 핀은 실드나 접지에 직결하지 마세요.'}`;
  const body=[
   ['전원을 분리하고 준비합니다',
    'DUT 대신 크기와 주파수를 정한 작은 신호를 넣어 <b>05 뒤에서 어떻게 보이는지</b> 확인합니다.',
    '<b>RF 끔.</b> DUT·DC 공급기·통신 PC·PoE·표시 전원을 분리하고 멀티미터로 잔류 전압을 확인합니다. 보호접지는 유지합니다.',
    '50 Ω 동축 3개, 피그테일 2개, 기준판, 독립 교정 키트, 멀티미터와 50 Ω 종단을 준비합니다. 피그테일은 여분의 50 Ω SMA 케이블을 가공해 씁니다. 주입 끝에 50 Ω 저항을 추가하지 않습니다.',
    lisn?'임시 링크 1개와 “무전원 RF 시험용, 통전 전 제거” 표찰을 준비합니다.':'시험용 UTP 한 개를 잘라 양쪽 플러그를 씁니다. 100 Ω ±0.1% 저항 5개는 두 기판에 한 세트를 돌려 씁니다.'],
   ['케이블 끝을 기준으로 교정합니다',
    '05를 빼고 두 측정 케이블 끝에서 50 Ω 개방·단락·부하·관통(SOLT) 교정을 합니다. 처음에는 <b>1 MHz, −40 dBm</b>으로 둡니다.',
    '독립 부하로 반사를 대조하고 부하를 뺀 뒤 관통을 확인합니다. 노출된 피그테일, 어댑터, 중간 케이블 오차는 남으므로 따로 기록합니다.',
    lisn?'신호와 귀환을 나란히 짧게 고정합니다. 동축 중심과 외피의 도통 및 절연 상태를 확인합니다.':
    '색 대신 도통으로 핀 번호를 확인합니다. 직렬 100 Ω과 병렬 25 Ω의 실측값을 적습니다. 직렬 저항을 둔 지그 끝에 50 Ω 부하를 달면 이상적인 입구는 150 Ω입니다.'],
   ['RF를 끄고 결선합니다',
    lisn?'<b>무전원·방전 확인 후에만</b> J2.1과 J2.2를 임시 단락하고 표찰을 붙입니다. J1·J3와 미사용 단자는 가립니다.':'두 통신 장비를 분리한 상태에서만 시험선을 연결합니다.',
    selection,settings,`${rf} → ${rx} J1, ${rx} J2 → P2. 내장 50 Ω 외에 병렬 종단을 추가하지 마세요.`],
   ['1 MHz에서 작은 신호를 넣습니다',
    '<b>LibreVNA 한 대</b>로 P1·P2를 번갈아 구동합니다. P1 송신 때의 S11·S21로 전달을 계산합니다. VNA 모드에서 IF BW 1 kHz, 평균 4회로 시작합니다.',
    '기준 배경을 RF 끔 상태에서 기록합니다. 1 MHz에서 <b>−40 → −30 → −20 dBm</b> 순으로 한 단계씩 올립니다. 50 Ω 가용 전력은 0.1 → 1 → 10 µW입니다.',
    '같은 주파수에서 실제 입력을 10 dB 올리면 전압은 3.162배입니다. 출력도 같은 비율로 변하는지 확인합니다. 각 단계의 복소 S11·S21·S12·S22를 저장합니다. 역방향이 누락되면 2포트 보정값을 쓰지 마세요.',
    '배선을 바꾸기 전 RF를 끕니다. 검증한 대역에서만 주파수를 늘립니다.'],
   ['두 입력 조건을 구분합니다',
    `<label class="v-frequency">주파수 <select id="vmhz">${points.map(([f])=>`<option value="${f}" ${mhz===f?'selected':''}>${f} MHz</option>`).join('')}</select></label>`,
    `<span class="vresult">소스 −40 dBm 가용 전력 <b>${dbm.toFixed(2)} dBm</b>이때 DUT 단자는 약 ${mv.toFixed(3)} mV RMS</span>`,
    `<span class="vresult">DUT 단자에 실제 1 mV RMS <b>${uv.toFixed(1)} µV RMS</b></span>`,
    `두 값은 모두 <b>${rx} 뒤 50 Ω 수신 모델값</b>입니다. 외부 케이블 손실과 실물 편차는 제외했습니다. 실측값이나 합격선으로 쓰지 마세요. ${shield?'SHIELD에는 DATA 기준을 적용하지 않습니다.':''}`],
   ['재연결한 뒤 결과를 기록합니다',
    'RF 끔·켬과 재연결 3회의 편차, 케이블·지그, 모드, 보정값과 실측값을 남깁니다. 원본 파일과 사진은 같은 시험 번호로 보관합니다.',
    'LibreVNA 한 대로는 전달과 변화량을 확인합니다. 독립 기준이 없으면 <b>절대 레벨 미검증</b>으로 기록합니다.',
    '독립 기준이 있을 때만 절대 레벨을 확인합니다. RF를 끄고 두 포트를 분리합니다. SA 수신 전용·TG 끔을 확인한 뒤 P2와 독립 기준 신호를 연결합니다. 1 → 2 MHz 피크 이동을 확인합니다. 2 MHz에는 별도 보정이 필요합니다.',
    lisn?'<b>RF를 끄고 J2 링크를 제거합니다.</b> 통전 전에 멀티미터로 단락 해제를 확인합니다.':'RF를 끄고 시험선을 분리해 통신선과 구별하여 보관합니다.']
  ][step-1];
  const anchor=['parts','fixture',mode,'signals','signals','run'][step-1];
  const lead=lisn?'전원선':'이더넷 '+(shield?'실드':'공통 모드');
  const network=diagram(lisn,pairs,shield,pins,selected,rx,rf);
  const illustration=benchSteps.injection(step,lisn,rx,uv,dbm);
  const captions=['준비물과 전원 분리','50 Ω 기준면 교정','시험선 결선','송신 레벨 · 가용 전력',mhz+' MHz · '+rx+' 뒤 예상값','기록과 분리'];
  const brief=[
   '<b>RF 끔.</b> DUT·DC·통신 PC·PoE·표시 전원을 분리합니다. 보호접지는 유지하고 잔류 전압을 확인하세요. 케이블 정전기를 제거하세요.',
   '05를 뺍니다. LibreVNA v1.6.5에서 <b>Window → Preferences → Acquisition</b>을 엽니다. 오른쪽 Vector Network Analyzer 첫 항목 <b>Always create the stimulus signal at all ports</b>가 선택됐는지 확인하세요. 두 케이블 끝에서 <b>2포트 SOLT 교정</b> 후 독립 기준으로 대조하세요. 무전원 VNA 시험만 P1·P2 교대 송신, 포트별 −40 dBm부터 최대 −20 dBm입니다.',
   (lisn?'<b>방전 확인 후에만 J2.1과 J2.2를 임시 단락</b>하고 표찰을 붙입니다. J1·J3는 가리세요.': '<b>통신 장비는 모두 분리합니다.</b>')+' '+selection+' <b>교정 후 RF를 끄고 05를 연결하세요. 무전원 VNA 시험만 P1·P2 교대 송신, 포트별 최대 −20 dBm입니다.</b>',
   '<b>1 MHz · IF BW 1 kHz · 평균 4회</b><br>RF를 끈 배경부터 기록합니다. P1·P2 교대 송신으로 포트별 −40 → −30 → −20 dBm(0.1 → 1 → 10 µW)에서 S11·S21·S12·S22를 모두 저장하세요. 매 단계 전압은 3.162배입니다. 변경 전 RF를 끄세요.',
   '',
   body.at(-1)+' 독립 기준이 없으면 <b>절대 레벨 미검증</b>으로 기록하세요.'
  ][step-1];
  const instructions=step===5?body.slice(1).map(txt=>`<p>${txt}</p>`).join(''):
   `<p>${brief}</p>${step===3?`<p>${settings}</p><p>${body.at(-1)}</p>`:''}
    ${step===1?'<p>50 Ω 동축 3개 · 피그테일 2개 · 기준판 · 독립 교정 키트 · 멀티미터 · 50 Ω 종단</p>':''}
    ${step!==3?`<details><summary>${['준비물 전체','교정과 지그 확인','','레벨별 설정과 기록','','재연결과 절대값 확인'][step-1]}</summary>${body.slice(1).map(txt=>`<p>${txt}</p>`).join('')}</details>`:''}`;
  host.innerHTML=`<div class="vbar"><strong class="case-name">${caseMenu.title('inject-'+mode)}</strong>
   <div class="voptions">${Object.entries(modes).map(([c,n])=>link(url(step,mode,c),n,c===choice)).join('')}</div>
   </div>
   <div class="vnav" role="group" aria-label="단계 선택">${steps.map((s,i)=>link(url(i+1),'<b>'+(i+1)+'</b>'+s,i+1===step)).join('')}</div>
   <div class="vnotice"><b>무전원 전용</b><span>${warning} ${step>=2&&step<=4?'<b>VNA는 P1·P2 교대 송신, 포트별 최대 −20 dBm. 통전 중 송신 금지.</b>':''}</span></div>
   <div class="vgrid"><div class="wire-paper"><div class="wire-heading"><h2>${lead} · ${captions[step-1]}</h2>${step===3?'<small>선을 눌러 양쪽 핀 확인</small>':link(url(3),'결선도 보기 ↗')}</div>
   <div class="network-scroll ${step===3?'':'v-illustration'}">${illustration||network}</div>
   <div class="vlines" ${step===3?'':'hidden'}>${lines.map(([label],i)=>`<button data-vline="${i}"><b>V${i+1}</b> ${label}</button>`).join('')}</div>
   <div class="wire-footer"><span><b>무전원 시험 전</b> 잔류 전압, 접지와 포트 정격을 확인하세요. 이 시험으로 통전 보호를 판정하지 않습니다.</span><a href="#guide/safe">첫 시험 확인 ↗</a></div></div>
   <article class="vsteps">
   <div class="vbody"><small>${step} / 6 단계</small><h2>${body[0]}</h2>
   ${instructions}
   ${step===5?`<details><summary>측정값과 비교하는 방법</summary>
    <p>지그 오차를 보정한 기준면의 복소 선형값으로 Γ = S11을 둡니다. ${lisn?'전압 전달비 H = S21 / (1 + Γ)입니다.':'Z입구 = 50 × (1 + Γ) / (1 − Γ), ZDUT = Z입구 − 실측 직렬 저항입니다. 전압 전달비 H = S21 / (1 + Γ) × Z입구 / ZDUT입니다.'}</p>
    <p>독립 기준과 복원한 DUT 전압의 차이가 평가한 측정 불확도를 넘으면 다시 확인합니다. 모델과의 차이만으로 합격 여부를 정하지 않습니다.</p></details>`:''}</div>
   <div class="vnext">${step>1?link(url(step-1),'← 이전'):'<button disabled>← 이전</button>'}${step<6?link(url(step+1),'다음 →',true):'<a download aria-current="true" href="data/known-signal-record.csv">시험 기록지 ↓</a>'}</div></article></div>
   <div class="vlinks"><a href="known-signal-check.html#${anchor}">이 단계의 부록 원문 ↗</a><a href="data/known-signal-expected.csv" download>모델 계산표 ↓</a><a href="data/known-signal-record.csv" download>기록 양식 ↓</a><a href="#wire/${mode}//${lisn?4:pairs}-banana-load">일반 측정 배선 ↗</a><span>소신호 전달 시험입니다. 과입력 보호·통전·통신 검사는 별도로 진행합니다.</span></div>`;
 }
 host.addEventListener('click',e=>{const t=e.target.closest('[data-vline]');if(t)details(+t.dataset.vline)});
 host.addEventListener('keydown',e=>{
  const t=e.target.closest('svg [data-vline]');
  if(t&&['Enter',' '].includes(e.key)){e.preventDefault();details(+t.dataset.vline)}
 });
 host.addEventListener('change',e=>{if(e.target.id==='vmhz'){freq=+e.target.value;draw();by('vmhz').focus({preventScroll:true})}});
 return {
  open(id,n,c){
   mode=id==='isn'?'isn':'lisn';
   const choices=mode==='isn'?['2d','4d','2s','4s']:['5p','5m','50p','50m'];
   choice=choices.includes(c)?c:choices[0];
   step=/^[1-6]$/.test(n)?+n:1;
   if(step!==5)freq=1;
   draw();history.replaceState(null,'',url());
  },
  get id(){return mode},
  turn(delta){if(step+delta>=1&&step+delta<=6)location.hash=url(step+delta)}
 };
})();
