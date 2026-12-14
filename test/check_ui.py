"""Use Playwright to check the two offline HTML documents at mobile and desktop widths.

Set CHROMIUM to an installed Chromium executable, or run playwright install chromium.
Set QA_IMAGES to an output folder for optional reference screenshots.
"""
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

D=Path(__file__).resolve().parents[1]/'doc'
BIN=os.environ.get('CHROMIUM')
IMAGES=os.environ.get('QA_IMAGES')
KEYS=['lisn','isn','probe','comb','coil']

def fit(page,w):
    assert page.evaluate('document.documentElement.scrollWidth')<=w,(page.url,w)

def save(page,w,key):
    if IMAGES:
        Path(IMAGES).mkdir(parents=True,exist_ok=True)
        page.screenshot(path=str(Path(IMAGES)/(key+str(w)+'.png')))

def press(locator):
    locator.evaluate('(e)=>e.click()')

def test(browser,w):
    p=browser.new_page(viewport={'width':w,'height':850},reduced_motion='reduce')
    p.set_default_timeout(3400)
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.goto((D/'EMC_Spec.html').as_uri()+'#lisn')
    for k in KEYS:
        p.evaluate("k=>location.hash='#'+k",k)
        p.wait_for_selector('article#'+k+':visible')
        assert p.locator('article:visible').count()==1
        if k=='probe':
            for v in ('AMP','BYPASS'):
                p.locator('[data-am='+v+']').click()
                assert json.loads(p.locator('#acmd').text_content())['mode']==v
        fit(p,w)
    p.goto((D/'EMC_Map.html').as_uri()+'#use/lisn/1')
    use=p.locator('#uc')
    assert '시제품 견적 후보 12종 13장' in use.locator('summary').first.text_content()
    # The static circuit data and the interactive walk-through share one HTML file.
    js=Path(D/'EMC_Map.html').read_text(encoding='utf-8')
    data=json.JSONDecoder().raw_decode(js.split('const SNAP=',1)[1])[0]
    assert data['P']['coil'][2]['pins']=={'1':'DUT_P1','2':'DUT_P2'}
    assert data['A']['coil']['ports']['J1']==[0,16.5]
    assert data['A']['coil']['ports']['J2']==[75,16.5]
    assert all('R2' in data['B'][k]['code'] for k in ('07','08','09','12','13','14','15'))
    assert all('M4.1' in data['B'][k]['code'] and data['B'][k]['state']=='시제품 견적 후보' for k in ('05A','05B'))
    assert data['B']['16']['code'].endswith('R5')
    assert '42 mm' not in js and '30 mm' not in js and 'D1 명령 표시' not in js
    for k in KEYS:
        use.locator('[data-k='+k+']').first.click()
        fit(p,w)
        if k!='coil':
            use.locator('#e06').click()
            pop=p.locator('#map06')
            for j in [0,1,2]:
                pop.locator('[data-page="'+str(j)+'"]').click()
                assert pop.locator('dialog').is_visible()
                assert pop.locator('img').evaluate('e=>e.naturalWidth>0')
                assert pop.locator('dialog').evaluate('e=>e.scrollWidth<=e.clientWidth+1')
                if j==0:
                    assert '시험 부하' in pop.locator('main').text_content()
                    assert 'M4.1' in pop.locator('#rxhdr').inner_text()
                if j==1:
                    text=pop.locator('main').text_content()
                    assert all(s in text for s in ['수신기가 손상되지 않아야','시제품 견적 후보','VNA 연결은 보류','M4.1 단독'])
                    if k=='probe':save(p,w,'rxlimits')
                if j<2: assert ('05B' if k=='isn' else '05A') in pop.locator('#rxhdr').inner_text()
            pop.locator('#close6').click()
        if k=='isn':
            use.locator('[data-setting=n][data-val="2"]').click()
            use.locator('[data-setting=cable][data-val="2"]').click()
            use.locator('[data-setting=sh][data-val="1"]').click()
            save(p,w,'isn2p')
            use.locator('[data-flow=target]').click()
            for rev in ('M1','M9'):
                press(use.locator('[data-test=rev][data-code="'+rev+'"]'))
                for model in ('rev22a','S4P'):
                    press(use.locator('[data-test=model][data-code="'+model+'"]'))
                    for n in (2,4):
                        press(use.locator('[data-test=n][data-code="'+str(n)+'"]'))
                        for f in ('0.15','1.5','30','37.15','62.5','80'):
                            press(use.locator('[data-test=freq][data-code="'+f+'"]'))
                            assert f'{rev} · {n}쌍 · {f} MHz' in use.locator('#panel21 h3').text_content()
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
            if k=='isn' and j in (2,6,8):save(p,w,'port'+str(j))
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
        assert len(seen)==dict(lisn=12,isn=14,probe=16,comb=13,coil=10)[k],(k,len(seen))
        assert not errors,errors
        print(w,k,len(seen),'steps,',count,'connector views',flush=True)
    for path in ('b/05A/J1','b/05B/J2','b/06/J5','w/dc/W7/14/1','w/eth/W9/14/1','w/both/W9/14/1','w/comb/G1/14/1'):
        p.evaluate("k=>location.hash='#'+k",path)
        p.wait_for_timeout(60)
        assert not errors,errors
    for path in ('b/07/J1','b/08/J1','b/08/J4','b/09/J3','b/12/J1','b/13/J1','b/14/J1','b/15/J1','b/16/J2','b/16/D1'):
        p.evaluate("k=>location.hash='#'+k",path)
        p.wait_for_timeout(70)
        assert not errors,errors
        assert p.locator('#pcb svg').count() and 'NaN' not in p.locator('#pcb').inner_html()
        assert p.locator('#ports .porthead b').text_content().startswith(path.split('/')[-1]),path
        if path=='b/09/J3':
            assert p.locator('#ports tbody tr').count()==2
            assert '32.56 mm' in p.locator('#ports').text_content()
        if path=='b/16/D1':
            assert '고정 적색' in p.locator('#ports').text_content()
    p.close()

def run_viewport(w):
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=BIN,args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu'])
        try:
            test(b,w)
        finally:
            b.close()

if __name__=='__main__':
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(run_viewport,[384,1150,320]))
    print('OK · three viewports · 65 steps per viewport · restart, R5 faults, RX limits, tables and pin maps')
