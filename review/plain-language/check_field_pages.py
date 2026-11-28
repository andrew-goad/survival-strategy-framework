import argparse,hashlib,json,os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
from lxml import html
from urllib.parse import urlsplit
parser=argparse.ArgumentParser(description="Check novice study pages offline and reconcile their links and build outputs.")
parser.add_argument("--candidate",type=Path,required=True)
parser.add_argument("--browser",default=os.environ.get("CHROME_BIN"))
parser.add_argument("--receipt",type=Path,required=True)
args=parser.parse_args()
if not args.browser: parser.error("Supply --browser or set CHROME_BIN.")
base=args.candidate.resolve()
pages=('baseball','sports','politics','dexter','television')
sys.path.insert(0,str(base/'tools'))
from build_field_studies import build
receipt={}
for name in pages:
 f=base/'docs/showcase'/f'{name}.html'
 initial=f.read_bytes();build(name);assert f.read_bytes()==initial
 doc=html.fromstring(initial)
 all_links=doc.xpath('//a/@href')
 for anchor in all_links:
  u=urlsplit(anchor)
  if u.scheme:
   assert u.scheme=='https';continue
  target=f if not u.path else f.parent/u.path;assert target.is_file(),target
  if u.fragment and target.suffix=='.html':assert html.fromstring(target.read_bytes()).xpath('//*[@id=$f]',f=u.fragment),(name,anchor)
 receipt[name]={'links_checked':len(all_links),'regenerated_byte_equal':True,'sha256':hashlib.sha256(initial).hexdigest(),'browser':[]}
hidden={'sports':'James Cook','baseball':'Coco Crisp','politics':'October 26','dexter':'Debra Morgan','television':'301'}
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=args.browser,args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--disable-extensions'])
 for width in (320,390,1440):
  context=b.new_context(offline=True,viewport={'width':width,'height':840})
  for name in pages:
   page=context.new_page(); errors=[];page.on('pageerror',lambda x:errors.append(str(x)))
   page.goto((base/'docs/showcase'/f'{name}.html').as_uri())
   def overflow():return page.evaluate('document.documentElement.scrollWidth>innerWidth')
   assert not overflow(), (name,width,'overflow before')
   def visible_text():return page.locator("body").inner_text()
   assert hidden[name] not in visible_text(),(name,width,'spoiled',hidden[name])
   assert len(page.locator('h1').inner_text())<92
   with_js=page.locator('#fs-time')
   if name=='television':
    assert page.locator('.fs-only-historical').is_visible()
    page.locator('#fs-hindsight > summary').click()
    assert not page.locator('.fs-only-historical').is_visible()
   assert with_js.is_visible(),(name,'slider')
   maximum=int(with_js.get_attribute('max'))
   with_js.fill(str(maximum)); assert page.locator('.fs-estimate').count()>=1
   page.locator('#case > div > details.fs-spoiler > summary').click()
   assert hidden[name] in visible_text(),(name,'missing reveal')
   page.locator('#fs-menu > summary').click();page.keyboard.press('Escape')
   assert page.locator('#fs-menu').get_attribute('open') is None
   assert not overflow() and not errors,(name,width,errors)
   receipt[name]['browser'].append(width);page.close()
  context.close()
 context=b.new_context(offline=True,java_script_enabled=False,viewport={'width':320,'height':740})
 for name in pages:
  page=context.new_page()
  page.goto((base/'docs/showcase'/f'{name}.html').as_uri())
  assert hidden[name] not in page.locator('body').inner_text()
  page.locator('.fs-spoiler > summary').click()
  assert hidden[name] in page.locator('body').inner_text()
  if name=='television':page.locator('#fs-hindsight > summary').click()
  assert page.locator('#fs-static').is_visible() and not page.locator('#fs-slider').is_visible()
  receipt[name]['no_javascript_native_disclosure_and_readout']=True
  page.close()
 context.close()
 b.close()
out=args.receipt
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(receipt,indent=2)+'\n')
print(out, sum(x['links_checked'] for x in receipt.values()), 'links;',sum(len(x['browser']) for x in receipt.values()),'browser page-width checks')
