from playwright.sync_api import sync_playwright,expect
from spanledger import *
import tempfile
with tempfile.TemporaryDirectory() as d,sync_playwright() as pw:
 f=Path(d)/'example.html';rows=read(Path(__file__).with_name('example.json'));f.write_text(render(rows,measure(rows)),encoding='utf8')
 b=pw.chromium.launch(executable_path=os.getenv('CHROME_BIN','/usr/bin/google-chrome'),chromium_sandbox=True)
 for w in [360,1280]:
  ctx=b.new_context(service_workers="block",viewport=dict(width=w,height=820),offline=True);errors=[]
  ctx.on('request',lambda r:errors.append(r.url) if not r.url.startswith('file:') else None)
  p=ctx.new_page();p.on('websocket',lambda ws:errors.append('socket'))
  p.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
  p.on('pageerror',lambda e:errors.append(str(e)))
  p.on('request',lambda r:errors.append(r.url) if not r.url.startswith('file:') else None)
  p.goto(f.as_uri());o=p.locator('output');expect(o).to_have_text('10400 ms covered')
  p.locator('input').last.uncheck();expect(o).to_have_text('9300 ms covered')
  for item in p.locator('input').all():item.uncheck()
  expect(o).to_have_text('0 ms covered');p.locator('button').click();expect(o).to_have_text('10400 ms covered')
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth') and not errors,errors
  bad=[dict(stage='</script><img>',start=0,end=1),dict(stage='W'*90,start=1,end=10**12)]
  hostile=Path(d)/'extreme.html';hostile.write_text(render(bad,measure(bad)),encoding='utf8')
  p.goto(hostile.as_uri());expect(o).to_have_text('1000000000000 ms covered')
  assert p.locator('img').count()==0 and p.evaluate('document.documentElement.scrollWidth<=innerWidth') and not errors,errors
  ctx.close();print(w,'PASS load, toggle, empty, reset, CSP and fit')
 b.close()
