"""Compare the updated reader paths with the prior sealed kit in a local browser."""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from playwright.sync_api import sync_playwright

p=argparse.ArgumentParser(description=__doc__)
p.add_argument("--candidate",type=Path,required=True)
p.add_argument("--prior",type=Path,required=True)
p.add_argument("--out",type=Path,required=True)
p.add_argument("--browser",required=True)
args=p.parse_args()
out=args.out.resolve(); out.mkdir(parents=True,exist_ok=True)
root=args.candidate.resolve()
files="input-guide.html input-guide.js question-studio.js framework-charts.js portable-studies.js".split()
previous=ZipFile(args.prior)
hash_data=lambda x:hashlib.sha256(x).hexdigest()
scenarios={}; screens={}
ticket_cfg=json.loads((root/'labs/your_question/input-example/question.json').read_text())
ticket_source=(root/'labs/your_question/input-example/tickets.csv').read_bytes()

def view(page,id):
    return page.locator(id).inner_text()

def download(page,selector):
    with page.expect_download() as event: page.locator(selector).click()
    return Path(event.value.path()).read_bytes()

def display(page,selector):
    e=page.locator(selector)
    e.evaluate("el=>{for(let n=el;n;n=n.parentElement)if(n.tagName==='DETAILS')n.open=true}")
    return e

def replay(page,version,width):
    data={}; errors=[]
    page.on("pageerror",lambda error:errors.append(str(error)))
    if version=="prior":
        # All shared controls and URL parameters stay the same. Only the five old
        # reader files are supplied, allowing both versions to run on this shell.
        for name in files:
            old=previous.read('docs/showcase/'+name)
            def intercept(data,ctype):
                return lambda route:route.fulfill(status=200,content_type=ctype,body=data)
            page.route("**/"+name,intercept(old,"text/html" if name.endswith(".html") else "application/javascript"))
    page.goto((root/'docs/showcase/input-guide.html').as_uri())
    guides=[]
    for ticket in ['T01','T02','T03','T04']:
        page.locator('#ig-ticket').select_option(ticket)
        guides.append([view(page,'#ig-id'),view(page,'#ig-start'),view(page,'#ig-stop'),view(page,'#ig-duration'),view(page,'#ig-event')])
    assert [v[-2:] for v in guides]==[['10','1'],['14','0'],['6','0'],['10','0']]
    data['guide_records']=guides
    page.goto((root/'docs/showcase/index.html').as_uri()+'#lesson')
    display(page,'#survival-lesson')
    curve=[]
    for month in [0,2,3,4,6,8,10]:
        page.locator('#lesson-month').select_option(str(month))
        curve.append([view(page,i) for i in ['#km-risk','#km-events','#km-censors','#km-remaining','#km-estimate']])
    assert curve[3]==['6','1','1','4','72.9%']
    data['curve']=curve
    display(page,'#qs-run')
    page.locator('#qs-model-sample').click()
    data['device_forecast']=view(page,'.qs-value')
    display(page,'#qs-config')
    cfg=download(page,'#qs-config')
    data['device_definition']=json.loads(cfg)
    data['device_source_sha256']=hash_data(download(page,'#qs-data'))
    display(page,'#portable-scorecard')
    data['device_scores']=page.locator('#portable-scorecard .portable-value').all_inner_texts()
    page.locator('#portable-scorecard button').nth(1).click()
    data['device_average_forecasts']=page.locator('#portable-scorecard .portable-value').all_inner_texts()
    if version=="candidate":
        page.locator('#portable-scorecard summary').click()
        assert 'decision trees' in page.locator('#portable-scorecard details').inner_text()
    page.locator('#qs-file').set_input_files({"name":"tickets.csv","mimeType":"text/csv","buffer":ticket_source})
    page.wait_for_function("document.querySelector('#qs-source').innerText.includes('tickets.csv')")
    for k in ('id_col','event_col','duration_col'):
        page.locator('#qs-'+k).select_option(ticket_cfg[k])
    for k in ('question','event','entry','censor','unit','horizon'):
        page.locator('#qs-'+k).fill(str(ticket_cfg[k]))
    page.locator('#qs-run').click()
    assert view(page,'.qs-value')=='66.7%'
    data['ticket_horizon']=view(page,'.qs-value')
    display(page,'#qs-config')
    data['ticket_config_sha256']=hash_data(download(page,'#qs-config'))
    assert json.loads(download(page,'#qs-config'))==ticket_cfg
    assert download(page,'#qs-data')==ticket_source
    data['ticket_source_sha256']=hash_data(ticket_source)
    page.locator('#qs-horizon').fill('15')
    page.locator('#qs-run').click()
    data['out_of_range']=view(page,'.qs-value')
    assert data['out_of_range']=='Beyond follow-up'
    assert page.locator('html').evaluate('e=>e.scrollWidth<=innerWidth+1')
    page.goto((root/'docs/showcase/index.html').as_uri()+'?study=treasury&asof=2023-12-29#apply')
    display(page,'#qs-run')
    data['earlier_treasury']=view(page,'#qs-source')
    assert '23 subject records' in data['earlier_treasury']
    display(page,'#qs-config')
    data['treasury_config_sha256']=hash_data(download(page,'#qs-config'))
    assert not errors,errors
    return data

with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=args.browser,args=['--no-sandbox','--disable-gpu','--disable-dev-shm-usage','--renderer-process-limit=2'])
    for width,height in [(390,844),(1440,960)]:
        for version in ('prior','candidate'):
            c=b.new_context(offline=True,viewport={'width':width,'height':height},accept_downloads=True)
            scenarios[width,version]=replay(c.new_page(),version,width)
            c.close()
        assert scenarios[width,'prior']==scenarios[width,'candidate']
    version=b.version;b.close()
receipt={'browser':version,'comparison':'Same figures, CSV bytes and JSON definitions across revised and prior reader files',
         'widths':[390,1440],'prior_archive_sha256':hash_data(args.prior.read_bytes()),
         'exercised':scenarios[390,'candidate'],'revised_sha256':{f:hash_data((root/'docs/showcase'/f).read_bytes()) for f in files}}
(out/'reader-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('Both screen sizes reproduced the prior inputs, results, source downloads and settings.')
