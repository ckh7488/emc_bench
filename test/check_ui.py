"""Check the offline index, overview, spec and usage map at mobile and desktop widths.

Set CHROMIUM to an installed Chromium executable, or run playwright install chromium.
Set QA_IMAGES to an output folder for optional reference screenshots.
"""
import csv
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

D=Path(__file__).resolve().parents[1]/'doc'
BIN=os.environ.get('CHROMIUM')
IMAGES=os.environ.get('QA_IMAGES')
KEYS=['lisn','isn','coil']

def fit(page,w):
    assert page.evaluate('document.documentElement.scrollWidth')<=w,(page.url,w)

def save(page,w,key):
    if IMAGES:
        Path(IMAGES).mkdir(parents=True,exist_ok=True)
        page.screenshot(path=str(Path(IMAGES)/(key+str(w)+'.png')))

def press(locator):
    locator.evaluate('(e)=>e.click()')

def check_receiver_bound(sheet,w):
    panel=sheet.locator('.rx-calc')
    fields=panel.locator('input')
    output=panel.locator('output')
    save=panel.locator('button')
    assert '미판정' in output.inner_text() and save.is_disabled()
    cases=[
        (('36','−52','8'),'B = 60 mV · 수치 조건만', True),
        (('0','-52','8'),'B = 60 mV · 수치 조건만', True),
        (('52','0','8'),'B = 60 mV · 수치 조건만', True),
        (('0','-120','5.7'),'B = 125.7 mV · 별도 확인', True),
        (('120','-40','5.699'),'B = 125.699 mV · 수치 조건만', True),
        (('120','-40','5.700'),'B = 125.7 mV · 별도 확인', True),
        (('1','-125.6','0.1'),'B = 125.7 mV · 별도 확인', True),
        (('10','-161','1'),'B = 162 mV · 별도 확인', True),
        (('36','-52',''),'누락', False),
        (('36','-52','0'),'오차 상한', False),
        (('36','-52','-8'),'오차 상한', False),
        (('0','0','1'),'0 V 기준', False),
        (('36','52','8'),'순서', False),
        (('36','22','8'),'0 V 기준', False),
        (('36','-52','8mV'),'단위 없이', False),
        (('36','-52','1.0001'),'단위 없이', False),
        (('36','-52','1e3'),'단위 없이', False),
    ]
    for values,contains,valid in cases:
        for i,value in enumerate(values):
            fields.nth(i).fill(value)
        assert contains in output.inner_text(), (w,values,output.inner_text())
        assert save.is_enabled()==valid
        assert sheet.locator('.rx-calc output[data-hold]').count()==int('수치 조건만' not in contains)
        if values[2]=='5.700' or values[1]=='−52':
            save.click()
            assert save.is_disabled()
    assert '포착 누락' in sheet.locator('.g-cap').inner_text()
    assert '펄스 모양과 관계없이' in sheet.locator('.g-cap').inner_text()
    assert '무전원 감도 확인' in sheet.locator('.g-cap').inner_text()
    assert '펄스 정격으로 쓰지 않는다' in sheet.locator('.g-cap').inner_text()
    assert sheet.locator('.g-go[href="#guide/record/1"]').count()==1


def check_catalog(p,w):
    p.goto((D/'index.html').as_uri())
    assert p.locator('nav.files a').count()==5
    links=p.locator('nav.files a').evaluate_all('xs=>xs.map(a=>a.getAttribute("href"))')
    assert [Path(x).name for x in links[:3]]==['외주_PCB_SMT_010205.zip','JLC_PCB_070809.zip','EMC_R5_BOM.xlsx']
    assert all((D/x).is_file() for x in links)
    assert '85품번' in p.locator('aside.note').inner_text()
    cards=p.locator('section[aria-label="현행 문서"] a')
    assert cards.count()==3
    fit(p,w)
    save(p,w,'catalog')
    cards.locator('h2').filter(has_text='한눈에 보기').click()
    assert p.locator('.metric strong').all_text_contents()==['7종','8장','175곳']
    for i,token in enumerate(('M2.4','R1.2')):
        p.locator(f'button[data-k="{i}"]').click()
        assert p.locator('article:visible').count()==1
        assert token in p.locator('article:visible').inner_text()
        fit(p,w)
        if i==1:save(p,w,'overview-lisn')
    for detail in p.locator('details').all():
        detail.locator('summary').click()
        fit(p,w)
    assert p.locator('img').evaluate_all('(xs) => xs.length === 1 && xs.every(x => x.naturalWidth > 0)')
    p.go_back()
    cards.locator('h2').filter(has_text='EMC Map').click()
    p.locator('#pcb').wait_for(state='visible')
    assert p.locator('#tab0').get_attribute('aria-pressed')=='true'
    fit(p,w)
    save(p,w,'guide')
    p.go_back()
    cards.locator('h2').filter(has_text='EMC Spec').click()
    p.locator('article#common').wait_for(state='visible')


def choose_case(p,w,key):
    if w>930:
        p.locator(f'#case-list [data-case="{key}"]').click()
    else:
        p.locator('#case-select').select_option(key)
    p.wait_for_function("""key=>document.querySelector('#case-list [aria-current]')?.dataset.case===key""",arg=key)
    assert p.locator('#case-list [aria-current]').count()==1
    assert p.locator('#case-select').input_value()==key
    fit(p,w)


def check_guide(p,w):
    p.goto((D/'EMC_Map.html').as_uri()+'#guide/start')
    ids = 'start safe receive lisn switch isn cable osl lpad coil result end record'.split()
    cases = 'start safe receive lisn inject-lisn switch isn inject-isn cable lpad osl coil result end record'.split()
    assert not p.locator('#usage-tabs,#dselect,.dside,#uc .series').count()
    assert p.locator('#case-select option').evaluate_all('xs=>xs.map(x=>x.value)')==cases
    assert p.locator('#case-list a').evaluate_all('xs=>xs.map(x=>x.dataset.case)')==cases
    assert p.locator('#case-list').is_visible()==(w>930)
    assert p.locator('#case-select').is_visible()==(w<=930)
    for case in cases:
        choose_case(p,w,case)
        assert p.locator('#desk:visible,#uc:visible,#verify:visible').count()==1
        if case in KEYS:
            assert p.locator('#uc [aria-current=step]').get_attribute('data-slide')=='0'
        elif case.startswith('inject-'):
            assert p.locator('#verify .vnav a').count()==6
            assert p.locator('#verify .voptions').count()==1
            assert '#verify/'+case[7:]+'/1/' in p.url
        elif case!='record':
            assert p.locator('#sheet-'+case+' .g-tabs [aria-current=step]').is_visible()
    choose_case(p,w,'start')
    assert p.locator('#desk article').count() == len(ids)
    assert p.locator('#desk a[href^="#guide/"]').evaluate_all(
        '(xs,ids)=>xs.every(x=>ids.includes(x.hash.split("/")[1]))', ids)
    assert p.locator('#desk .droutes a').count() == 4
    p.locator('#desk .droutes a').first.click()
    p.locator('#uc #heading').wait_for(state='visible')
    assert p.locator('#uc [data-k]').count()==0
    notes=p.locator('#uc #step-notes')
    notes.click()
    p.locator('#sheet-lisn').wait_for(state='visible')
    checked=p.locator('#sheet-lisn .g-now input')
    checked.check()
    assert '1 / 5' in p.locator('#dseen').inner_text()
    notes.click()
    assert p.locator('#desk').is_hidden()
    assert p.url.endswith('#use/lisn/1')
    notes.click()
    assert checked.is_checked()
    p.locator('[data-resetchecks]').click()
    assert not checked.is_checked()
    p.locator('#uc .next').click()
    assert p.locator('#desk').is_hidden()
    assert p.url.endswith('#use/lisn/2')
    nsteps=0
    for key in ids:
        # Earlier manuals link directly to these printable sheets.
        p.goto((D/'EMC_Map.html').as_uri()+'#guide/'+key+'/1')
        sheet=p.locator('#sheet-'+key)
        sheet.wait_for(state='visible')
        assert p.locator('#case-select').input_value()==key
        assert p.locator('#desk article:visible').count()==1
        assert sheet.locator('.dstop').is_visible()
        fit(p,w)
        assert sheet.evaluate('e=>e.scrollWidth <= e.clientWidth+1'), (w,key)
        if key!='record':
            tabs=sheet.locator('.g-tabs button')
            assert tabs.count()==sheet.locator('.dsteps input').count()
            for i,button in enumerate(tabs.all()):
                button.click()
                nsteps+=1
                assert button.get_attribute('aria-current')=='step'
                assert sheet.locator('.dsteps input:visible').count()==1
                assert sheet.locator('.g-head h3').inner_text()
                assert sheet.locator('.g-art svg:visible,.droutes:visible').count()==1,(key,i)
                assert 'NaN' not in sheet.locator('.g-art').inner_html()
                if key=='safe' and i==4:
                    check_receiver_bound(sheet,w)
                    assert '0 / 5' in p.locator('#dseen').inner_text()
                    fit(p,w)
                if key=='result' and i==3:
                    assert 'Signal ID' in sheet.locator('.g-cap').inner_text()
                if key=='receive' and i==0:
                    pic=sheet.locator('.g-art').text_content()
                    assert '정격 50 Ω 시험 부하' in pic and '수신기와 PC 분리' in pic
                    assert '기동부터 종료까지 유지' in pic
                    assert '전원·RF 차단' in pic and '방전 확인 후 부하 분리' in pic
                    assert sheet.locator('.g-art svg image[href$="limiter-top.webp"]').count()==2
                if key=='receive' and i==3:
                    assert sheet.locator('[data-option=rx]').count()==3
                for choice in sheet.locator('.g-choice button').all():
                    choice.click()
                    assert choice.get_attribute('aria-pressed')=='true'
                    if choice.get_attribute('data-option')=='rx':
                        state=['시험 부하','차단·방전','검증 후 수신'][int(choice.get_attribute('data-choice'))]
                        assert state in sheet.locator('.g-art svg').get_attribute('aria-label')
                fit(p,w)
                if w==1150 or key=='safe':
                    for contact in sheet.locator('.g-art [data-contact]').all():
                        wire=contact.get_attribute('data-contact')
                        contact.locator('text').click()
                        assert p.locator('#wire-modal[open] .wire-end').count()==2
                        assert wire in p.locator('#wire-detail h2').inner_text()
                        p.keyboard.press('Escape')
                        assert '#guide/'+key in p.url
            tabs.first.click()
            if key=='safe':
                sheet.locator('[data-zoomstep]').click()
                assert p.locator('#dzoom[open] svg [data-contact]').count()==4
                p.keyboard.press('Escape')
                sheet.locator('[data-move="1"]').click()
                assert '#guide/safe/2' in p.url
                sheet.locator('[data-move="-1"]').click()
                assert p.url.endswith('#guide/safe')
            sheet.locator('[data-full]').click()
            assert sheet.locator('.dsteps label:visible').count()==tabs.count()
        for board in sheet.locator('.dboard').all():
            assert 'NaN' not in board.inner_html()
            board.click()
            assert p.locator('#dzoom[open] :is(svg,img)').count()==1
            p.locator('#dzoom [data-enlarge]').click()
            p.wait_for_function("""() => {
                const pane = document.querySelector("#dzoom .magnify")
                return pane && pane.scrollWidth > pane.clientWidth
            }""")
            fit(p,w)
            p.keyboard.press('Escape')
        if key in ('switch','osl'):
            wanted = (['JP5 2–3, 4–5','JP5 1–2, 3–4','JP6 2–3, 4–5','JP6 1–2, 3–4']
                      if key=='switch' else ['모두 열기','J8만 닫기','J9만 닫기','J10만 닫기'])
            for i,choice in enumerate(wanted):
                sheet.locator('.dchoices button').nth(i).click()
                assert choice in sheet.locator('.dstate').inner_text()
                count = (2 if i<2 else 4) if key=='switch' else int(i>0)
                assert sheet.locator('.dstate line').count()==count
                fit(p,w)
        if key in ('switch','isn','osl','record'):
            save(p,w,'guide-'+key)
    assert nsteps==52
    assert p.locator('#sheet-result .dsteps + .dtbl tr').evaluate_all(
        'rows=>rows.map(r=>r.cells.length)')==[3,3,3,3]
    assert '정격 50 Ω 시험 부하 1개' in p.locator('#sheet-start .dtbl').inner_text()
    assert '전환기' not in p.locator('#desk').text_content()
    bounds=p.locator('#sheet-safe > .dtbl').text_content()
    assert all(v in bounds for v in ('보류 우선','B < 125.7 mV','B ≥ 125.7 mV','부하를 유지'))
    assert not any(v in bounds for v in ('허용 근거 없는 펄스','정상 운전과 같은','B와 무관하게'))
    assert '짧거나 평균 전력이 낮아도' in bounds
    assert '기동·종료 구간은 잡음 판정에서 뺀다' in p.locator('#sheet-receive').text_content()
    assert 'SA 수신 전용·TG 끔' in p.locator('#sheet-receive').text_content()
    assert 'DUT를 먼저 종료' in p.locator('#sheet-end').text_content()
    assert '별도 보호 모듈 없이' in p.locator('#sheet-coil .dstop').inner_text()
    assert 'J1 끝에서 교정' in p.locator('#sheet-osl .dsteps label').last.inner_text()
    assert p.locator('#sheet-cable .dfig td').all_text_contents()==[
        '2P','1·2','3·6','미연결','미연결','4P','1·2','3·6','4·5','7·8']
    fixture = p.locator('#sheet-osl').inner_text()
    assert all(x in fixture for x in ('8핀은 모두 J6 중심과 직결','J8·9·10을 모두 뺀다','J1.1에 센서 +','지그와 VNA를 분리'))
    power = p.locator('#sheet-lisn').inner_text()
    assert '71.9 V' not in power and all(x in power for x in ('90→10%', '최대 전류', '직결', '모의 부하'))
    assert 'JP16 1–2' in p.locator('#sheet-switch').inner_text()
    assert p.locator('#desk .dform textarea').count()==13
    rx=p.locator('#rx-record').input_value().splitlines()
    assert len(rx)==2 and 'B 60 mV · 수치만 충족, 판정 전' in rx[0] and 'B 125.7 mV · 부하 유지' in rx[1]
    record=p.locator('#sheet-record')
    assert record.is_visible() and '01 또는 02 설정' in record.inner_text()
    assert all(x not in record.inner_text() for x in ('프로브','프리앰프'))
    first=p.locator('#desk textarea').first
    first.fill('경로 확인 · 05A')
    p.locator('#tab0').click()
    p.locator('#tab4').click()
    assert first.input_value()=='경로 확인 · 05A'
    with p.expect_download() as item:
        p.locator('[data-export]').click()
    saved=item.value.path().read_text(encoding='utf-8-sig')
    assert all(row in saved for row in rx) and '05 출력 선별' in saved
    assert '경로 확인 · 05A' in saved and '프로브' not in saved and '프리앰프' not in saved
    p.once('dialog',lambda dialog:dialog.accept())
    p.locator('[data-clear]').click()
    assert first.input_value()==p.locator('#rx-record').input_value()==''
    p.emulate_media(media='print')
    assert p.locator('#desk article:visible').count()==len(ids)
    assert p.locator('#case-menu').is_hidden()
    p.emulate_media(media='screen')
    assert p.locator('nav [data-tab]').count()==3
    p.locator('#tab0').click()
    p.locator('#pcb').wait_for(state='visible')
    p.emulate_media(media='print')
    assert p.locator('#desk').is_hidden()
    p.emulate_media(media='screen')


def check_verification(p,w):
    p.goto((D/'EMC_Map.html').as_uri()+'#guide/start')
    choose_case(p,w,'inject-lisn')
    p.locator('#verify:visible').wait_for()
    assert '무전원' in p.locator('#verify .vnotice').inner_text()
    assert p.locator('#tab4').get_attribute('aria-pressed')=='true'
    assert p.locator('#verify .vnav a').count()==6
    for i in range(6):
        p.locator('.vnav a').nth(i).click()
        p.wait_for_function("n=>document.querySelector('.vbody small').textContent.includes(n+' / 6')",arg=i+1)
        detail=p.locator('#verify .vbody').inner_text()
        if i==1:
            assert all(t in detail for t in ('Window → Preferences → Acquisition','Vector Network Analyzer','Always create the stimulus signal at all ports'))
            assert '2포트 SOLT' in detail and 'P1·P2 교대 송신' in detail
        if i==3:
            assert 'S11·S21·S12·S22' in detail and '−40 → −30 → −20 dBm' in detail
        assert p.locator('#verify .network-scroll svg:visible').count()==1
        assert 'NaN' not in p.locator('#verify .network-scroll').inner_html()
        fit(p,w)
    assert 'J2 링크를 제거' in p.locator('.vbody').inner_text()
    for path,expected in [('lisn/3/5m','J4.2'),('isn/3/2d','1·2·3·6'),('isn/3/4d','1~8'),('isn/3/2s','금속 실드')]:
        p.goto((D/'EMC_Map.html').as_uri()+'#verify/'+path)
        p.wait_for_function("t=>document.querySelector('.vbody').textContent.includes(t)",arg=expected)
        assert 'P1·P2 교대 송신' in p.locator('#verify .vbody').inner_text()
        assert '최대 −20 dBm' in p.locator('#verify .vnotice').inner_text()
        assert 'NaN' not in p.locator('#verify svg').inner_html()
        for i in range(4):
            p.locator(f'#verify svg [data-vline="{i}"] text').click()
            p.locator('#wire-modal[open]').wait_for()
            assert p.locator('#wire-detail .wire-end').count()==2
            if i==0:
                assert expected in p.locator('#wire-detail table').inner_text()
            if i==2:
                assert ('05A J1' if path.startswith('lisn') else '05B J1') in p.locator('#wire-detail table').inner_text()
            p.keyboard.press('Escape')
        fit(p,w)
    p.locator('.vlinks a[href^="#wire/"]').click()
    p.locator('#wiring .verify-link').click()
    p.locator('#verify:visible').wait_for()
    assert '#verify/isn/1/2d' in p.url
    p.locator('.vnav a').nth(4).click()
    p.locator('#vmhz').wait_for(state='visible')
    assert '50.7 µV' in p.locator('.vbody').inner_text()
    p.select_option('#vmhz','10')
    assert '50.9 µV' in p.locator('.vbody').inner_text()
    save(p,w,'injection')
    with (D/'data/known-signal-expected.csv').open(encoding='utf-8-sig') as f:
        expected={}
        for r in csv.DictReader(f):
            expected.setdefault(r['mode'],[]).append([float(r['frequency_hz'])/1e6,
              round(float(r['receiver_mVrms'])*1000,3),float(r['rx_dBm_at_source_minus40']),
              float(r['dut_mVrms_at_source_minus40'])])
    js=(D/'assets/r5-verify.js').read_text(encoding='utf-8')
    assert json.JSONDecoder().raw_decode(js.split('const reference=',1)[1])[0]==expected


def test(browser,w):
    p=browser.new_page(viewport={'width':w,'height':850},reduced_motion='reduce')
    p.set_default_timeout(3400)
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    check_catalog(p,w)
    assert p.locator('article#common:visible .rulegroup li').count()==12
    assert p.locator('#common .model a').count()==3
    assert p.locator('nav [aria-current]').get_attribute('href')=='#common'
    fit(p,w)
    save(p,w,'common')
    for k in KEYS:
        p.evaluate("k=>location.hash='#'+k",k)
        p.wait_for_selector('article#'+k+':visible')
        assert p.locator('article:visible').count()==1
        if k=='lisn':
            panel=p.locator('#lisn').text_content()
            assert all(token in panel for token in ('제작 기준','M2.4','3,328행','5.6 pF','21.46%'))
        if k=='isn':
            panel=p.locator('#isn')
            assert panel.locator('.checks div').all_text_contents()==['0.15 MHz35 dB 이상','1.5 MHz55 dB 이상','30 MHz55 dB 이상']
            assert panel.locator('details.gear summary b').all_text_contents()==['02','07','08','05B']
            side=panel.locator('.designside')
            assert 'R1.2' in side.inner_text() and '고정 감쇠기' in side.inner_text()
            assert '05B' in side.text_content() and '50 Ω' in side.text_content()
            assert '격벽' not in panel.inner_text()
            save(p,w,'isn-spec')
        fit(p,w)
    check_guide(p,w)
    check_verification(p,w)
    p.goto((D/'EMC_Map.html').as_uri()+'#use/lisn/1')
    use=p.locator('#uc')
    assert '정격 50 Ω 시험 부하' in use.locator('summary').first.text_content()
    use.locator('.scope > summary').click()
    use.locator('.rules > summary').click()
    assert use.locator('.rules li').count()==12 and use.locator('.rules a').count()==3
    fit(p,w)
    use.locator('.scope > summary').click()
    # The static circuit data and the interactive walk-through share one HTML file.
    js=Path(D/'EMC_Map.html').read_text(encoding='utf-8')
    data=json.JSONDecoder().raw_decode(js.split('const SNAP=',1)[1])[0]
    ports=json.JSONDecoder().raw_decode(js.split('const A={...SNAP.A,...',1)[1])[0]['lisn']['ports']
    assert [ports[f'J{j}.{pin}'] for j in (1,2) for pin in (1,2)]==[[11,134],[31,134],[42,146],[47.08,146]]
    assert data['P']['coil'][2]['pins']=={'1':'DUT_P1','2':'DUT_P2'}
    assert data['A']['coil']['ports']['J1']==[0,16.5]
    assert data['A']['coil']['ports']['J2']==[75,16.5]
    assert all('R2' in data['B'][k]['code'] for k in ('07','08','09'))
    assert all('M4.2' in data['B'][k]['code'] for k in ('05A','05B'))
    assert '42 mm' not in js and '30 mm' not in js and 'D1 명령 표시' not in js
    for k in KEYS:
        choose_case(p,w,k)
        fit(p,w)
        if k in ('lisn','isn'):
            use.locator('#open').click()
            form=use.locator('form')
            form.locator('[name=mhz]').fill('30')
            form.locator('.absolute summary').click()
            for field,value in dict(raw=26,factor=14,limit=42,error=1,repeat=1).items():
                form.locator('[name='+field+']').fill(str(value))
            answer=use.locator('#answer')
            assert '40.00 dBµV' not in answer.text_content()
            form.locator('[name=cal]').select_option('1')
            assert '40.00 dBµV · 여유 2.00 dB' in answer.text_content()
            assert '다시 측정' in answer.text_content()
            assert use.locator('dialog[open]').evaluate('e=>e.scrollWidth<=e.clientWidth+1')
            save(p,w,k+'level')
            form.locator('[name=mhz]').fill('30.01')
            assert form.locator('[name=cal]').input_value()=='0'
            assert not form.locator('[name=raw]').input_value()
            if k=='isn':
                assert not form.locator('.absolute').is_visible()
            use.locator('#done').click()
        if k!='coil':
            use.locator('#rxHelp').click()
            pop=p.locator('#rxPanel')
            for j in [0,1]:
                pop.locator('[data-page="'+str(j)+'"]').click()
                assert pop.locator('dialog').is_visible()
                assert pop.locator('img').evaluate('e=>e.naturalWidth>0')
                assert pop.locator('dialog').evaluate('e=>e.scrollWidth<=e.clientWidth+1')
                if j==0:
                    assert '시험 부하' in pop.locator('main').text_content()
                    assert 'M4.2' in pop.locator('#rxhdr').inner_text()
                if j==1:
                    text=pop.locator('main').text_content()
                    assert all(s in text for s in ['수신기가 손상되지 않아야','무전원 M4.2 두 장','먼저 50 Ω 시험 부하','M4.2 단독'])
                if j<2: assert ('05B' if k=='isn' else '05A') in pop.locator('#rxhdr').inner_text()
            pop.locator('#close6').click()
        if k=='isn':
            use.locator('[data-setting=n][data-val="2"]').click()
            use.locator('[data-setting=cable][data-val="1"]').click()
            use.locator('[data-setting=sh][data-val="1"]').click()
            save(p,w,'isn2p')
            use.locator('[data-flow=target]').click()
            for n in (2,4):
                press(use.locator(f'[data-test=n][data-code="{n}"]'))
                for cable in ('0.00','0.46'):
                    press(use.locator(f'[data-test=cable][data-code="{cable}"]'))
                    assert f'R1.2 · {n}쌍 · {cable} m' in use.locator('#panel21 h3').first.text_content()
                    assert 'NaN' not in use.locator('#panel21').text_content()
            use.locator('#close21').click()
        if k in ('lisn','isn'):
            use.locator('#manual-demo').click()
            pop=p.locator('#device-help')
            assert pop.locator('dialog').is_visible()
            assert set(pop.locator('[data-device]').all_text_contents())=={'01 LISN','02 ISN'}
            for device in ('isn','lisn',k):
                pick=pop.locator('[data-device='+device+']')
                pick.click()
                assert pick.get_attribute('aria-pressed')=='true'
                assert pop.locator('main svg').count() and '프리앰프' not in pop.inner_text()
            pop.locator('#close').click()
        use.locator('#pins').click()
        count=use.locator('[data-pin]').count()
        for j in range(count):
            press(use.locator('[data-pin="'+str(j)+'"]'))
            assert use.locator('#pinFigure svg').count()
            assert 'NaN' not in use.locator('#pinFigure').inner_html()
            if k=='coil' and j in (0,1):
                assert 'J3.1' in use.locator('#pinFigure').text_content()
                assert '32.56 mm' in use.locator('#pinFigure').text_content()
                save(p,w,'jig'+str(j))
            if k=='isn' and j in (1,3,4):save(p,w,'port'+str(j))
        use.locator('#pinClose').click()
        if k=='isn':
            use.locator('[data-setting=n][data-val="4"]').click()
            use.locator('[data-setting=cable][data-val="0"]').click()
            assert use.locator('[data-setting=sh][data-val="1"]').is_disabled()
        seen=[]
        for t in range(25):
            name=use.locator('#heading').text_content()
            if name in seen: break
            seen.append(name)
            if (k,t) in (('lisn',5),('isn',7)):
                path=use.locator('#art .full-path svg')
                port='05A J2 → P1' if k=='lisn' else '05B J2 → P2'
                assert path.locator('image[href$="limiter-top.webp"]').count()==2
                diagram=path.text_content()
                assert all(label in diagram for label in ('50 Ω 시험 부하','전원·RF 차단','방전 확인 후 부하 분리',port))
            if k=='lisn' and t==11:
                hint=use.locator('#hint').text_content()
                assert '고정 감쇠가 없는 구성' in hint and 'M2.4는 J5에서' in hint
            if k=='isn':
                assert '전류 프로브' not in name and 'M9' not in name
                if '통신 상대 쪽 잡음' in name:
                    assert '55 dB 이상' in use.locator('#art').text_content()
                    assert 'RF 과입력 제한' in use.locator('#art').text_content()
                    save(p,w,'isn-decoupling-')
            assert 'NaN' not in use.locator('#art').inner_html()
            if (k,t) in [('lisn',1),('lisn',2),('lisn',4),('isn',2),('isn',4),('isn',6)]:
                contacts=use.locator('#art [data-contact]')
                assert contacts.count()==(1 if (k,t) in [('lisn',1),('isn',4)] else 2)
                for trace in contacts.all():
                    trace.locator('text').click()
                    assert p.locator('#wire-modal[open] .wire-end').count()==2
                    p.keyboard.press('Escape')
                    assert '#use/'+k in p.url
            fit(p,w)
            if (k,t) in (('lisn',0),('isn',0),('isn',2)):
                save(p,w,k+str(t)+'_')
            nxt=use.locator('.next')
            if nxt.is_disabled():break
            nxt.click()
        if k=='isn':
            assert any('통신 상대 쪽 잡음' in name for name in seen)
        assert len(seen)==dict(lisn=12,isn=14,coil=10)[k],(k,len(seen))
        assert not errors,errors
        print(w,k,len(seen),'steps,',count,'connector views',flush=True)
    for path in ('b/06/J5','print','use/comb/1','b/16/J2','b/12/J1','use/probe/1','guide/probe','guide/amp'):
        p.evaluate("k=>location.hash='#'+k",path)
        p.wait_for_timeout(60)
        assert not errors,errors
        assert '#b/01/' in p.url,p.url
    assert p.locator('#chooser option').count()==8
    assert p.locator('nav [data-tab]').all_text_contents()==['기판 1','와이어링 다이어그램 2','사용법 3']
    for path in ('b/01/JP3','b/02-2P/J1','b/02-4P/J5','b/05A/J1','b/05B/J2','b/07/J1','b/08/J1','b/08/J4','b/09/J3'):
        p.evaluate("k=>location.hash='#'+k",path)
        p.wait_for_timeout(70)
        assert not errors,errors
        assert p.locator('#pcb svg').count() and 'NaN' not in p.locator('#pcb').inner_html()
        assert p.locator('#component-list tr').count()>0
        for side in ('top','angle'):
            if side=='angle':p.locator('#oblique').click()
            assert p.locator('#pcb image').evaluate("""async (el,side)=>{
                const image=new Image();image.src=el.getAttribute('href');await image.decode();
                return image.src.endsWith('-'+side+'.webp') && image.naturalWidth>1500;
            }""",side)
        p.locator('#face').click()
        assert p.locator('#pcb [data-port]').count()>=2
        assert p.locator('#ports .porthead b').text_content().startswith(path.split('/')[-1]),path
        fit(p,w)
        if path=='b/09/J3':
            assert p.locator('#ports tbody tr').count()==2
            assert '32.56 mm' in p.locator('#ports').text_content()
    check_wiring(p,w)
    p.close()

def check_wiring(p,w):
    p.goto((D/'EMC_Map.html').as_uri()+'#wire/both')
    p.wait_for_function("document.querySelector('#tab1').getAttribute('aria-pressed') === 'true'")
    assert p.locator('#tab1').get_attribute('aria-pressed')=='true'
    assert p.locator('svg.network [data-wire]').count()==10
    # The copper/ethernet paths themselves and the W labels are separate click targets.
    line=p.locator('svg.network [data-cable="W3"] path').last
    pt=line.evaluate("""e=>{const p=e.getPointAtLength(26).matrixTransform(e.getScreenCTM());
        return [p.x,p.y]}""")
    if 0<pt[0]<w and 0<pt[1]<p.viewport_size['height']:
        p.mouse.click(*pt)
        assert p.locator('#wire-modal').is_visible()
        assert '05A J1' in p.locator('#wire-detail').inner_text()
        p.keyboard.press('Escape')
    for wire in range(1,11):
        p.locator('svg.network [data-wire=\"W'+str(wire)+'\"]').click()
        detail=p.locator('#wire-detail')
        assert detail.locator('.wire-end').count()==2
        assert detail.locator('tbody tr').count() in (2,9)
        assert detail.locator('h2').inner_text().startswith('W'+str(wire)+' ·')
        fit(p,w)
        p.locator('#wire-modal form button').click()
    p.locator('#wiring [data-setting=pairs]').select_option('2')
    p.locator('.wire-list [data-wire=W6]').click()
    assert '02-2P J1' in p.locator('#wire-detail').inner_text()
    assert '2쌍판 미연결' in p.locator('#wire-detail').inner_text()
    p.keyboard.press('Escape')
    p.locator('#wiring [data-setting=power]').select_option('terminal')
    p.locator('.wire-list [data-wire=W1]').click()
    assert '01 J2' in p.locator('#wire-detail').inner_text()
    assert 'SUP_POS' in p.locator('#wire-detail').inner_text()
    p.keyboard.press('Escape')
    p.locator('.wire-list [data-wire=W3]').focus()
    p.keyboard.press('Enter')
    assert '05A J1' in p.locator('#wire-detail').inner_text()
    p.keyboard.press('Escape')
    p.locator('#wiring [data-setting=receiver]').select_option('receiver')
    p.locator('.wire-list [data-wire=W4]').click()
    assert '05A용 수신 입력 P1' in p.locator('#wire-detail').inner_text()
    assert '기동부터 종료까지 결선을 유지' in p.locator('#wire-detail').inner_text()
    assert p.locator('#wiring .wire-footer a').get_attribute('href')=='#guide/receive/4'
    p.keyboard.press('Escape')
    p.locator('.wire-list [data-wire=W9]').click()
    assert '05B용 수신 입력 P2' in p.locator('#wire-detail').inner_text()
    save(p,w,'wiring')

def check_lisn_comparison(browser,w):
    p=browser.new_page(offline=True,viewport={"width":w,"height":900})
    errors=[]
    p.on("pageerror",lambda e: errors.append(str(e)))
    p.goto((D.parent/'hw/bench_r5/lisn/comparison/compare.html').as_uri())
    assert '24.349' in p.locator('#finding').inner_text()
    for i in range(5):
        p.locator('button').nth(i).click()
        fit(p,w)
        if i==1:
            assert '71.720' in p.locator('#finding').inner_text()
            p.select_option('#l','5')
            assert '42.895' in p.locator('#finding').inner_text()
            p.select_option('#v','60')
            assert '79.076' in p.locator('#finding').inner_text()
    assert not errors,errors
    p.close()

def run_viewport(w):
    with sync_playwright() as pw:
        b=pw.chromium.launch(**({'executable_path':BIN} if BIN else {'channel':'chrome'}),args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu'])
        try:
            check_lisn_comparison(b,w)
            test(b,w)
        finally:
            b.close()

if __name__=='__main__':
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(run_viewport,[384,1150,320]))
    print('OK · three viewports · 15 cases · 13 sheets · 36 walkthrough steps · 8 boards · 10 wires · 6 injection steps and 4 connections')
