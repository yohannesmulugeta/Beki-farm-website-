"""Check chapter controls, CTA timing and responsive editorial composition."""
import threading,json
from check_cinematic import Handler,ThreadingHTTPServer,OUT,state,go
from playwright.sync_api import sync_playwright

def run():
 server=ThreadingHTTPServer(('127.0.0.1',4184),Handler)
 threading.Thread(target=server.serve_forever,daemon=True).start()
 report=[]
 with sync_playwright() as p:
  browser=p.chromium.launch()
  for width,height in [(375,812),(390,844),(768,1024),(1024,768),(1440,900),(1920,1080)]:
   page=browser.new_page(viewport={'width':width,'height':height})
   page.goto('http://127.0.0.1:4184/Beki-farm-website-/',wait_until='networkidle')
   page.wait_for_function('document.querySelector(".cinematic").dataset.mode==="scroll"')
   for fraction in [0,.25,.5,.75,1,.5,0]:
    current=go(page,fraction);index=min(4,int(fraction*4)+1)
    assert page.locator('[data-scene-number]').inner_text()==f'{index:02}'
    assert page.locator('progress').get_attribute('aria-valuetext').startswith(f'Scene {index} of 4:')
    assert page.locator('.cinematic-actions').evaluate('(e)=>!e.inert')==(index==4)
    assert page.locator('.cinematic-scroll-cue').evaluate('(e)=>getComputedStyle(e).opacity')==('1' if fraction==0 else '0')
    copy=page.locator('.cinematic-copy').bounding_box();footer=page.locator('.cinematic-footer').bounding_box()
    assert copy['y']>page.locator('header').bounding_box()['height']+10,(width,'text under navigation',copy)
    assert copy['y']+copy['height']<footer['y']-12,(width,'text overlaps progress',copy,footer)
    for button in page.locator('.cinematic-marker').all():
     box=button.bounding_box();assert box['width']>=44 and box['height']>=44
    if index==4:
     for button in page.locator('.cinematic-actions .btn').all():assert button.bounding_box()['height']>=48
    if fraction<1:assert 'is-past-hero' not in (page.locator('header').get_attribute('class') or '')
    else:assert 'is-past-hero' in (page.locator('header').get_attribute('class') or '')
   page.locator('.cinematic-marker').nth(1).focus()
   page.wait_for_function('getComputedStyle(document.querySelectorAll(".cinematic-marker-label")[1]).opacity==="1"')
   page.locator('.cinematic-marker').nth(1).press('Enter')
   page.wait_for_function('document.querySelector(".cinematic").dataset.scene==="2"')
   page.locator('#about').scroll_into_view_if_needed();page.wait_for_timeout(650)
   page.screenshot(path=str(OUT/f'editorial-about-{width}.png'))
   page.locator('#products').scroll_into_view_if_needed();page.wait_for_timeout(650)
   page.screenshot(path=str(OUT/f'editorial-products-{width}.png'))
   steps=page.locator('#growers .steps');steps.scroll_into_view_if_needed();page.wait_for_timeout(650)
   assert steps.locator('li').count()==5
   boxes=steps.locator('.step').evaluate_all('(s)=>s.map(e=>({x:e.getBoundingClientRect().x,y:e.getBoundingClientRect().y}))')
   if width<=850:assert all(boxes[i+1]['y']>boxes[i]['y'] for i in range(4))
   else:assert max(x['y'] for x in boxes)-min(x['y'] for x in boxes)<1
   page.screenshot(path=str(OUT/f'editorial-growers-{width}.png'))
   page.locator('#contact').scroll_into_view_if_needed();page.wait_for_timeout(650)
   assert page.get_by_role('link',name='Contact Beki Farm',exact=True).is_visible()
   page.screenshot(path=str(OUT/f'editorial-contact-{width}.png'))
   assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
   report.append({'width':width,'chapterStates':7,'ctaTiming':True,'textAndControlsSeparated':True,'processLayout':True})
   page.close()
  browser.close()
 server.shutdown()
 (OUT/'refinement-results.json').write_text(json.dumps(report,indent=2))
 print(json.dumps(report,indent=2))

if __name__=='__main__':run()
