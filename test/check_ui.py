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
KEYS=['lisn','isn','probe','coil']

def fit(page,w):
    assert page.evaluate('document.documentElement.scrollWidth')<=w,(page.url,w)

def save(page,w,key):
    if IMAGES:
        Path(IMAGES).mkdir(parents=True,exist_ok=True)
        page.screenshot(path=str(Path(IMAGES)/(key+str(w)+'.png')))

def press(locator):
    locator.evaluate('(e)=>e.click()')

def check_catalog(p,w):
    p.goto((D/'index.html').as_uri())
    assert p.locator('nav.files a').count()==4
    assert '132품번' in p.locator('aside.note').inner_text()
    cards=p.locator('section[aria-label="현행 문서"] a')
    assert cards.count()==3
    fit(p,w)
    save(p,w,'catalog')
    cards.locator('h2').filter(has_text='한눈에 보기').click()
    assert p.locator('.metric strong').all_text_contents()==['12종','13장','269곳']
    assert 'R5.4' in p.locator('body').text_content()
    with (D.parent/'hw/bench_r5/quote/model_results.csv').open(encoding='utf-8-sig') as f:
        gains={r['Parameter']:float(r['Value']) for r in csv.DictReader(f)
               if r['Board']=='16_AMP' and r['Case']=='100MHz'}
    for level in (-60, -70, -90, -40):
        if level != -60:
            p.locator('#level').fill(str(level))
        for key,model in [('amp','AMP_with_05'),('bypass','BYP_with_05')]:
            expected=f"{level+gains[model]:.2f}".replace('-','−')
            assert p.locator('#'+key).text_content()==expected
    for i,token in enumerate((f"{gains['AMP_with_05']:.2f} dB",'M2.4','R1.2')):
        p.locator(f'button[data-k="{i}"]').click()
        assert p.locator('article:visible').count()==1
        assert token in p.locator('article:visible').inner_text()
        fit(p,w)
        if i==1:save(p,w,'overview-lisn')
    for detail in p.locator('details').all():
        detail.locator('summary').click()
        fit(p,w)
    assert p.locator('img').evaluate_all('(xs) => xs.length === 6 && xs.every(x => x.naturalWidth > 0)')
    p.go_back()
    cards.locator('h2').filter(has_text='EMC Map').click()
    p.locator('#sheet-start').wait_for(state='visible')
    assert p.locator('#tab4').get_attribute('aria-pressed')=='true'
    fit(p,w)
    save(p,w,'guide')
    p.go_back()
    cards.locator('h2').filter(has_text='EMC Spec').click()
    p.locator('article#common').wait_for(state='visible')


def check_guide(p,w):
    p.goto((D/'EMC_Map.html').as_uri())
    ids = 'start safe receive lisn switch isn cable probe amp osl lpad coil result end record'.split()
    assert p.locator('#dselect option').evaluate_all('xs=>xs.map(x=>x.value)') == ids
    assert p.locator('#desk article').count() == len(ids)
    assert p.locator('#desk a[href^="#guide/"]').evaluate_all(
        '(xs,ids)=>xs.every(x=>ids.includes(x.hash.split("/")[1]))', ids)
    assert p.locator('#desk .droutes a').count() == 5
    p.locator('#desk .droutes a').first.click()
    p.wait_for_selector('#sheet-lisn:visible')
    p.locator('#sheet-lisn input').first.check()
    assert '1 / 5' in p.locator('#dseen').inner_text()
    p.locator('#sheet-lisn .ddemo').click()
    p.locator('#uc #heading').wait_for(state='visible')
    assert p.locator('#uc [data-k=comb]').count()==0
    p.locator('#uc .dreturn a').first.click()
    p.locator('#sheet-lisn').wait_for(state='visible')
    assert p.locator('#sheet-lisn input').first.is_checked()
    p.locator('[data-resetchecks]').click()
    assert not p.locator('#sheet-lisn input').first.is_checked()
    for key in ids:
        if w>980:
            p.locator(f'.dside a[href="#guide/{key}"]').click()
        else:
            p.locator('#dselect').select_option(key)
        sheet=p.locator('#sheet-'+key)
        sheet.wait_for(state='visible')
        assert p.locator('#desk article:visible').count()==1
        assert sheet.locator('.dstop').is_visible()
        fit(p,w)
        assert sheet.evaluate('e=>e.scrollWidth <= e.clientWidth+1'), (w,key)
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
        if key in ('switch','isn','probe','osl','record'):
            save(p,w,'guide-'+key)
    assert p.locator('#sheet-cable .dfig td').all_text_contents()==[
        '2P','1·2','3·6','미연결','미연결','4P','1·2','3·6','4·5','7·8']
    fixture = p.locator('#sheet-osl').inner_text()
    assert all(x in fixture for x in ('8핀은 모두 J6 중심과 직결','J8·9·10을 모두 뺀다','J1.1에 센서 +','지그와 VNA를 분리'))
    power = p.locator('#sheet-lisn').inner_text()
    assert '71.9 V' not in power and all(x in power for x in ('90→10%', '최대 전류', '직결', '모의 부하'))
    assert 'JP16 1–2' in p.locator('#sheet-switch').inner_text()
    assert p.locator('#desk .dform textarea').count()==12
    first=p.locator('#desk textarea').first
    first.fill('경로 확인 · 05A')
    p.locator('#tab2').click()
    p.locator('#tab4').click()
    assert first.input_value()=='경로 확인 · 05A'
    with p.expect_download() as item:
        p.locator('[data-export]').click()
    assert '경로 확인 · 05A' in item.value.path().read_text(encoding='utf-8-sig')
    p.once('dialog',lambda dialog:dialog.accept())
    p.locator('[data-clear]').click()
    assert first.input_value()==''
    p.emulate_media(media='print')
    assert p.locator('#desk article:visible').count()==len(ids)
    assert p.locator('.dside').is_hidden()
    p.emulate_media(media='screen')
    assert p.locator('nav [data-tab]').count()==3
    p.locator('#tab2').click()
    p.locator('#uc .scope').wait_for(state='visible')
    p.emulate_media(media='print')
    assert p.locator('#desk').is_hidden()
    p.emulate_media(media='screen')


def test(browser,w):
    p=browser.new_page(viewport={'width':w,'height':850},reduced_motion='reduce')
    p.set_default_timeout(3400)
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    check_catalog(p,w)
    assert p.locator('article#common:visible .rulegroup li').count()==12
    assert p.locator('#common .model a').count()==5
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
        if k=='probe':
            panel=p.locator('#probe')
            assert '50 Ω 기준 약 20 dB' in panel.inner_text()
            assert '30 MHz~1 GHz' in panel.inner_text() and '3 GHz' in panel.inner_text()
            assert panel.locator('img').evaluate_all('(xs) => xs.length === 2 && xs.every(x => x.naturalWidth > 0)')
        if k=='isn':
            panel=p.locator('#isn')
            assert panel.locator('.checks div').all_text_contents()==['0.15 MHz35 dB 이상','1.5 MHz55 dB 이상','30 MHz55 dB 이상']
            assert panel.locator('details.gear summary b').all_text_contents()==['02','07','08','05B']
            side=panel.locator('.designside')
            assert 'R1.2' in side.inner_text() and '고정 감쇠기' in side.inner_text()
            assert '05B' in side.text_content() and '50 Ω' in side.text_content()
            assert '격벽' not in panel.inner_text()
            save(p,w,'isn-spec')
        if k=='probe':
            for v in ('AMP','BYPASS'):
                p.locator('[data-am='+v+']').click()
                assert json.loads(p.locator('#acmd').text_content())['mode']==v
        fit(p,w)
    check_guide(p,w)
    p.goto((D/'EMC_Map.html').as_uri()+'#use/lisn/1')
    use=p.locator('#uc')
    assert '이번 제작 구성 12종 13장' in use.locator('summary').first.text_content()
    use.locator('.scope > summary').click()
    use.locator('.rules > summary').click()
    assert use.locator('.rules li').count()==12 and use.locator('.rules a').count()==5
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
    assert all(data['B'][k]['code'].endswith('R3') for k in ('12','13','14','15'))
    assert all('M4.2' in data['B'][k]['code'] for k in ('05A','05B'))
    assert data['B']['16']['code'].endswith('R5.4')
    assert '42 mm' not in js and '30 mm' not in js and 'D1 명령 표시' not in js
    for k in KEYS:
        use.locator('[data-k='+k+']').first.click()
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
                    if k=='probe':save(p,w,'rxlimits')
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
        if k=='probe':
            use.locator('#e16').click()
            pop=p.locator('#help16')
            def machine(choice):
                pop.locator('[data-op='+choice+']').click()
            machine('a1')
            assert pop.locator('[data-op=a1]').get_attribute('aria-pressed')=='true'
            assert '정상 소등' in pop.locator('main').text_content()
            machine('fault16')
            assert '고정 적색' in pop.locator('main').text_content()
            assert pop.locator('[data-op=a1]').is_disabled()
            assert pop.locator('[data-op=a0]').get_attribute('aria-pressed')=='true'
            save(p,w,'fault16')
            machine('fault16')
            assert '정상 소등' in pop.locator('main').text_content()
            assert pop.locator('[data-op=a0]').get_attribute('aria-pressed')=='true'
            machine('a1')
            machine('reamp')
            assert pop.locator('[data-op=a0]').get_attribute('aria-pressed')=='true'
            machine('a1')
            machine('pamp')
            assert pop.locator('[data-op=a1]').is_disabled()
            assert pop.locator('[data-op=a0]').get_attribute('aria-pressed')=='true'
            machine('pamp')
            assert pop.locator('[data-op=a0]').get_attribute('aria-pressed')=='true'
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
            fit(p,w)
            if (k,t) in (('lisn',0),('isn',0),('isn',2),('probe',0),('probe',1),('probe',5),('probe',13)):
                save(p,w,k+str(t)+'_')
            if k=='probe' and t==5:
                use.locator('[data-setting=amp][data-val="1"]').click()
                assert 'BYPASS' in use.locator('#art').inner_text() or '우회' in use.locator('#art').text_content()
            nxt=use.locator('.next')
            if nxt.is_disabled():break
            press(nxt)
        if k=='isn':
            assert any('통신 상대 쪽 잡음' in name for name in seen)
        assert len(seen)==dict(lisn=12,isn=14,probe=16,coil=10)[k],(k,len(seen))
        assert not errors,errors
        print(w,k,len(seen),'steps,',count,'connector views',flush=True)
    for path in ('b/06/J5','w/dc/W7/14/1','print','use/comb/1'):
        p.evaluate("k=>location.hash='#'+k",path)
        p.wait_for_timeout(60)
        assert not errors,errors
        assert p.url.endswith('#guide/start'),p.url
    assert p.locator('#chooser option').count()==13
    for path in ('b/01/JP3','b/02-2P/J1','b/02-4P/J5','b/05A/J1','b/05B/J2','b/07/J1','b/08/J1','b/08/J4','b/09/J3','b/12/J1','b/13/J1','b/14/J1','b/15/J1','b/16/J2','b/16/D1'):
        p.evaluate("k=>location.hash='#'+k",path)
        p.wait_for_timeout(70)
        assert not errors,errors
        assert p.locator('#pcb svg').count() and 'NaN' not in p.locator('#pcb').inner_html()
        assert p.locator('#ports .porthead b').text_content().startswith(path.split('/')[-1]),path
        fit(p,w)
        if path=='b/09/J3':
            assert p.locator('#ports tbody tr').count()==2
            assert '32.56 mm' in p.locator('#ports').text_content()
        if path=='b/16/D1':
            assert '고정 적색' in p.locator('#ports').text_content()
    p.close()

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
        b=pw.chromium.launch(executable_path=BIN,args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu'])
        try:
            check_lisn_comparison(b,w)
            test(b,w)
        finally:
            b.close()

if __name__=='__main__':
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(run_viewport,[384,1150,320]))
    print('OK · three viewports · 15 sheets · 52 diagram steps · export, restart, R5 faults, RX limits, tables and pin maps')
