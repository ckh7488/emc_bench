"""Offline smoke and inverse checks. Set CHROMIUM for a local browser executable."""
from screen import *
import os
from playwright.sync_api import sync_playwright

def file(name,data):
    return dict(name=name,mimeType='text/plain',buffer=data.encode())

def test(p):
    errs=[]
    p.on('pageerror',lambda e:errs.append(str(e)))
    p.goto((ROOT/'doc/LISN_M22.html').as_uri())
    q=p.locator
    for w in (390,1330):
        p.set_viewport_size(dict(width=w,height=900))
        for i in (3,0,1,2):
            if i==3:
                p.evaluate('tab(3)')
                for v in ('24','60'):
                    for cap in ('0.1','1','100','10'):
                        q('#powerCase').select_option(v)
                        q('#capacity').select_option(cap)
                        assert q('#fallChart polyline').count()==2
                        assert 'NaN' not in q('#fallChart').inner_html()
                        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
                assert q('#peak50').inner_text()=='67.07 V'
            p.evaluate('k=>tab(k)',i)
            for k in range(6 if i==0 else 1):
                if i==0:p.evaluate('k=>show(k)',k)
                assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'),(i,k,w)
                if (out:=os.environ.get('SHOTS')) and (k in (0,4)):
                    p.screenshot(path=out+f'/guide{w}_{i}_{k}.png',full_page=True)
    p.evaluate('tab(1)')
    for k in ('nominal','opposed','matched_caps'):
        p.evaluate('k=>demo(k)',k)
        assert 'NaN' not in q('#demo').text_content()
        print(q('#demo').text_content()[:82])
    assert p.evaluate("""()=>{try{touch('# MHz S MA R 75\\n1 0 0',1);return false}catch(e){return true}}""")
    assert p.evaluate("""()=>Math.abs(touch('# GHz S DB R 50\\n1 -20 90',1)[0][1][1]-.1)<1e-12""")
    assert p.evaluate("""()=>Math.abs(touch('# kHz S MA R 50\\n1 .1 0',1)[0][1][0]-.1)<1e-12""")
    for u in [5,50]:
        q('#mode').select_option(value='+')
        q('#u').select_option(label=str(u)+' µH')
        f=FREQ[FREQ<=(108 if u==5 else 30)*1e6]
        g=(reference(f,u)-50)/(reference(f,u)+50)
        lines=['# Hz S RI R 50']
        for x,r in zip(f,g):
            h=.10*(1+r)
            lines.append(f'{x} {r.real} {r.imag} {h.real} {h.imag} {h.real} {h.imag} 0 0')
        q('#f0').set_input_files(file('known.s2p','\n'.join(lines)))
        q('#f1').set_input_files(file('iso.s2p','# Hz S RI R 50\n'+'\n'.join(f'{x} 0 0 0.0001 0 0.0001 0 0 0' for x in f)))
        q('#checked').check();q('#analyse').click()
        p.wait_for_function("!$('export').disabled || $('out').classList.contains('warn')")
        assert not q('#export').is_disabled(),q('#out').inner_text()
        data=np.loadtxt(p.evaluate('csvText').splitlines()[1:],delimiter=',')
        assert abs(data[:,2]-data[:,1]).max()<1e-6
        assert np.allclose(data[:,5],20) and np.allclose(data[:,6],80 if u==5 else 60)
        for j,m in it.product(('J3','J4'),('CM','DM')):
            q('#conn').select_option(index=int(j[1])-3)
            q('#mode').select_option(value=m)
            prefix=f'{u}/{j}/{m}/'
            # Non-diagonal EUT S matrix. H chosen to recover the exact four anchors from the generator.
            samples=json.loads((OUT/'synthetic.json').read_text())['nominal']
            ex={float(k.split('/')[-1])*1e6:complex(*v) for k,v in samples.items() if k.startswith(prefix)}
            sheets=[['# Hz S RI R 50'] for _ in range(3)]
            for x in f:
                v=ex.get(x,.002+.001j)
                c,d=(.1,.1*v) if m=='CM' else (.1*v,.1)
                a,b=(c-d)/2,(c+d)/2
                hp,hn=1.15*a+.02*b,.02*a+.95*b
                sheets[0].append(f'{x} .15 0 .02 0 .02 0 -.05 0')
                for l,r,h in [(1,.15,hp),(2,-.05,hn)]:
                    sheets[l].append(f'{x} {r} 0 {h.real} {h.imag} {h.real} {h.imag} 0 0')
            for k,l in enumerate(sheets):q('#f'+str(k)).set_input_files(file(str(k)+'.s2p','\n'.join(l)))
            q('#checked').check();q('#analyse').click()
            p.wait_for_function("!$('export').disabled")
            assert p.evaluate('Object.hasOwn(records,path())'),q('#out').inner_text()
    q('#bare').check();q('#rank').click()
    text=q('#recommend').inner_text()
    print(text[:100])
    assert '5.6 pF' in text and '6.81' in text
    q('#clear').click()
    assert not p.evaluate('Object.keys(records).length')
    assert not errs,errs
    print('HTML OK')
if __name__=='__main__':
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM'),headless=True)
        page=b.new_page()
        page.set_default_timeout(5000)
        test(page)
        b.close()
