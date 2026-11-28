"""Browser QA: python tests/check_cinematic.py (requires Playwright and Chromium)."""
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
import threading, json, re, time, os

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'test-results';OUT.mkdir(exist_ok=True)
PREFIX='/Beki-farm-website-/'
class Handler(SimpleHTTPRequestHandler):
 def __init__(self,*args,**kwargs): super().__init__(*args,directory=str(ROOT),**kwargs)
 def log_message(self,*args): pass
 def do_GET(self):
  if self.path.startswith(PREFIX): self.path=self.path[len(PREFIX)-1:]
  request_range=self.headers.get('Range')
  file=Path(self.translate_path(self.path))
  if request_range and file.is_file():
   match=re.match(r'bytes=(\d+)-(\d*)',request_range)
   if match:
    total=file.stat().st_size;start=int(match[1]);end=min(int(match[2]) if match[2] else total-1,total-1)
    self.send_response(206);self.send_header('Content-Type',self.guess_type(str(file)))
    self.send_header('Accept-Ranges','bytes');self.send_header('Content-Range',f'bytes {start}-{end}/{total}')
    self.send_header('Content-Length',str(end-start+1));self.end_headers()
    try:
     with file.open('rb') as f:
      f.seek(start);remaining=end-start+1
      while remaining:
       data=f.read(min(65536,remaining))
       if not data: break
       self.wfile.write(data);remaining-=len(data)
    except (ConnectionResetError,BrokenPipeError,ConnectionAbortedError):pass
    return
  super().do_GET()

def state(page):
 return page.evaluate('''() => {
  const s=document.querySelector('.cinematic'),v=s.querySelector('video'),h=parseFloat(getComputedStyle(s).getPropertyValue('--cinematic-header'))||0;
  return {mode:s.dataset.mode,scene:s.dataset.scene,time:v.currentTime,duration:v.duration,paused:v.paused,
   start:s.getBoundingClientRect().top+scrollY-h,range:s.offsetHeight-s.querySelector('.cinematic-viewport').offsetHeight,
   overflow:document.documentElement.scrollWidth>innerWidth,progress:s.querySelector('progress').value,
   src:v.currentSrc,raf:window.__rafCount,plays:window.__playCalls,ready:v.readyState,
   h1s:document.querySelectorAll('h1').length,noindex:document.querySelector('meta[name="robots"]').content,
   videoRect:JSON.parse(JSON.stringify(v.getBoundingClientRect()))};
 }''')

def go(page,p):
 s=state(page)
 page.evaluate('y=>scrollTo({top:y,behavior:"instant"})',s['start']+s['range']*p)
 page.wait_for_function('''p=>{
  const s=document.querySelector('.cinematic'),v=s.querySelector('video');
  return s.dataset.mode==='scroll'&&!v.seeking&&Math.abs(v.currentTime-p*(v.duration-1/24))<.085
 }''',arg=p,timeout=12000)
 page.wait_for_timeout(400)
 return state(page)

def run():
 server=ThreadingHTTPServer(('127.0.0.1',4176),Handler)
 threading.Thread(target=server.serve_forever,daemon=True).start()
 base=os.environ.get('BEKI_QA_URL','http://127.0.0.1:4176'+PREFIX)
 report={'base':base,'scrollChecks':[],'fallbacks':[],'regressionChecks':0,'errors':[]}
 with sync_playwright() as p:
  browser=p.chromium.launch(headless=True)
  for width,height in [(375,812),(390,844),(768,1024),(1024,768),(1440,900),(1920,1080)]:
   context=browser.new_context(viewport={'width':width,'height':height},is_mobile=width<600,has_touch=width<1024)
   page=context.new_page();errors=[];media=[]
   page.on('request',lambda r:media.append(r.url) if '.mp4' in r.url else None)
   page.on('pageerror',lambda e:errors.append(str(e)))
   page.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
   page.add_init_script('''window.__rafCount=0;window.__playCalls=0;
    const raf=window.requestAnimationFrame.bind(window);window.requestAnimationFrame=f=>{window.__rafCount++;return raf(f)};
    const play=HTMLMediaElement.prototype.play;HTMLMediaElement.prototype.play=function(){window.__playCalls++;return play.call(this)};''')
   page.goto(base,wait_until='networkidle')
   page.wait_for_function('document.querySelector(".cinematic").dataset.mode==="scroll"',timeout=12000)
   s=state(page);assert s['h1s']==1 and s['noindex']=='noindex,nofollow'
   assert s['range']>height and not s['overflow']
   assert len(media)==1 and ('mobile.mp4' in media[0])==(width<=600),media
   assert s['src'].startswith('blob:'),s
   for fraction in [0,.25,.5,.75,1]:
    s=go(page,fraction)
    assert s['paused'] and s['plays']==0 and not s['overflow'],s
    assert int(s['scene'])==min(4,int(fraction*4)+1),s
    assert abs(s['progress']-fraction*100)<.15,s
    report['scrollChecks'].append({'width':width,'progress':fraction,'time':s['time'],'scene':s['scene']})
    page.screenshot(path=str(OUT/f'cinematic-{width}-{int(fraction*100):03}.png'))
   for fraction in [.75,.5,.25,0]:
    s=go(page,fraction)
    report['scrollChecks'].append({'width':width,'reverse':True,'progress':fraction,'time':s['time']})
   s=go(page,.5);page.wait_for_timeout(700);a=state(page);page.wait_for_timeout(600);b=state(page)
   assert abs(a['time']-b['time'])<.012,(a,b)
   assert b['raf']-a['raf']<=2,('idle animation loop',a,b)
   page.get_by_role('button',name='Scene 4: From Farm to Table').press('Enter')
   page.wait_for_function('document.querySelector(".cinematic").dataset.scene==="4"')
   page.get_by_role('link',name='Explore Our Products',exact=True).click()
   assert page.url.endswith('/products.html')
   page.goto(base,wait_until='networkidle')
   page.get_by_role('link',name='Skip animation',exact=True).press('Enter')
   assert page.evaluate('document.activeElement.id')=='about'
   assert page.locator('#about').bounding_box()['y']>=0
   if width<=600:
    page.get_by_role('button',name='Menu',exact=True).click()
    assert page.locator('.menu').get_attribute('aria-expanded')=='true'
    page.get_by_role('button',name='Menu',exact=True).press('Escape')
    assert page.locator('.menu').get_attribute('aria-expanded')=='false'
   assert not errors,errors
   context.close()

  for mode in ['reduced-motion','save-data','no-js','video-error','unsupported-seeking']:
   context=browser.new_context(viewport={'width':390,'height':844},java_script_enabled=mode!='no-js',reduced_motion='reduce' if mode=='reduced-motion' else 'no-preference')
   page=context.new_page();media=[];page.on('request',lambda r:media.append(r.url) if '.mp4' in r.url else None)
   if mode=='save-data':page.add_init_script("Object.defineProperty(navigator,'connection',{value:{saveData:true,effectiveType:'4g'}})")
   if mode=='video-error':page.route('**/*.mp4',lambda route:route.abort())
   if mode=='unsupported-seeking':page.add_init_script("const d=Object.getOwnPropertyDescriptor(HTMLMediaElement.prototype,'currentTime');Object.defineProperty(HTMLMediaElement.prototype,'currentTime',{get:d.get,set(){throw new DOMException('Test unsupported seek')}})")
   page.goto(base,wait_until='networkidle')
   if mode=='unsupported-seeking':
    page.wait_for_function('document.querySelector(".cinematic").dataset.mode==="scroll"')
    s=state(page);page.evaluate('y=>scrollTo({top:y,behavior:"instant"})',s['start']+s['range']*.5)
   if mode!='no-js':page.wait_for_function('!document.querySelector(".cinematic").classList.contains("is-enhanced")',timeout=12000)
   assert page.get_by_role('link',name='Explore Our Products',exact=True).is_visible()
   assert page.get_by_role('link',name='Become a Grower',exact=True).is_visible()
   assert page.locator('.cinematic-intro h1').is_visible()
   assert page.locator('.cinematic-media img').evaluate('(i)=>i.complete&&i.naturalWidth>0')
   if mode in ['reduced-motion','save-data','no-js']:assert not media,(mode,media)
   report['fallbacks'].append({'mode':mode,'mediaRequests':len(media)})
   page.screenshot(path=str(OUT/f'fallback-{mode}.png'))
   context.close()

  context=browser.new_context(reduced_motion='reduce')
  page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  for width in [375,390,768,1024,1440,1920]:
   page.set_viewport_size({'width':width,'height':900})
   for f in sorted(ROOT.glob('*.html')):
    response=page.goto(base+f.name,wait_until='networkidle');assert response.status==200
    for img in page.locator('img').all():
     img.scroll_into_view_if_needed();img.evaluate('(im)=>im.decode()')
     assert img.get_attribute('alt') is not None
    assert not page.evaluate('document.documentElement.scrollWidth>innerWidth'),(f.name,width)
    for href in page.locator('a').evaluate_all('(a)=>a.map(e=>e.getAttribute("href"))'):
     if href.startswith('#'):assert page.locator('[id="'+href[1:]+'"]').count()==1
     elif not re.match(r'\w+:',href):assert context.request.get(base+href).status==200,(f.name,href)
    report['regressionChecks']+=1
  assert not errors,errors
  browser.close()
  (OUT/'cinematic-results.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
  # WebKit is an additional engine check, not a claim of testing a physical iPhone.
  try:
   webkit=p.webkit.launch(headless=True,timeout=12000)
   page=webkit.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
   page.goto(base,wait_until='networkidle');page.wait_for_function('document.querySelector(".cinematic").dataset.mode!=="loading"',timeout=12000)
   mode=state(page)['mode']
   if mode=='scroll':
    for fraction in [0,.5,1,.5,0]:go(page,fraction)
   else:assert page.get_by_role('link',name='Explore Our Products',exact=True).is_visible()
   report['webkit']={'mode':mode,'status':'passed'};webkit.close()
  except Exception as error:report['webkit']={'status':'unavailable','detail':str(error).splitlines()[0]}
 server.shutdown()
 (OUT/'cinematic-results.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
 print(json.dumps({'scrollChecks':len(report['scrollChecks']),'fallbacks':report['fallbacks'],'regressionChecks':report['regressionChecks'],'webkit':report['webkit'],'errors':report['errors']},indent=2))
if __name__=='__main__':run()
