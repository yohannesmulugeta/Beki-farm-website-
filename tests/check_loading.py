"""Exercise a cold media response while the rest of the homepage remains interactive."""
import asyncio,threading,json
from playwright.async_api import async_playwright
from check_cinematic import Handler,ThreadingHTTPServer,OUT

async def run():
 server=ThreadingHTTPServer(('127.0.0.1',4179),Handler)
 threading.Thread(target=server.serve_forever,daemon=True).start()
 async with async_playwright() as p:
  browser=await p.chromium.launch(headless=True)
  page=await browser.new_page(viewport={'width':390,'height':844})
  async def delayed(route):
   await asyncio.sleep(8)
   await route.continue_()
  await page.route('**/*.mp4',delayed)
  await page.goto('http://127.0.0.1:4179/Beki-farm-website-/',wait_until='domcontentloaded')
  await page.locator('.cinematic-media img').evaluate('(im)=>im.decode()')
  assert await page.locator('.cinematic').get_attribute('data-mode')=='loading'
  assert await page.get_by_role('link',name='Skip animation',exact=True).is_visible()
  await page.get_by_role('button',name='Menu',exact=True).click()
  assert await page.locator('.menu').get_attribute('aria-expanded')=='true'
  await page.get_by_role('button',name='Menu',exact=True).press('Escape')
  assert await page.locator('.menu').get_attribute('aria-expanded')=='false'
  await page.get_by_role('button',name='Scene 4: From Farm to Table',exact=True).click()
  assert await page.get_by_role('link',name='Explore Our Products',exact=True).is_visible()
  await page.wait_for_function('document.querySelector(".cinematic").dataset.mode==="scroll"',timeout=15000)
  await page.wait_for_function('document.querySelector("video").currentTime>5',timeout=10000)
  await page.get_by_role('button',name='Scene 2: Rooted in Nature',exact=True).click()
  await page.wait_for_function('document.querySelector("video").currentTime<3',timeout=10000)
  assert await page.locator('video').evaluate('(v)=>v.paused')
  result={'coldResponseDelaySeconds':8,'posterVisible':True,'navigationWorksWhileLoading':True,'finalCTAAvailableWhileLoading':True,'videoRecovered':True,'forwardAndReverse':True}
  (OUT/'loading-results.json').write_text(json.dumps(result,indent=2))
  print(json.dumps(result,indent=2))
  await browser.close()
 server.shutdown()
if __name__=='__main__':asyncio.run(run())
