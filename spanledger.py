"""Measure the union of overlapping CI steps. All timestamps are integer milliseconds."""
import stat,os
import argparse,base64,hashlib,html,json,sys
from pathlib import Path

def regular(path):
    with_fd=os.open(path,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW)
    f=os.fdopen(with_fd,'rb')
    if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
        f.close()
        raise ValueError('Regular files only')
    return f

def css(src):
    style=src.split('<style>')[1].split('</style>')[0]
    return src.replace('@css',base64.b64encode(hashlib.sha256(style.encode()).digest()).decode())

def measure(rows):
    if not isinstance(rows,list) or not 1<=len(rows)<=1000:
        raise ValueError('Expected 1 to 1000 spans')
    events={}
    for i,row in enumerate(rows):
        if type(row)!=dict or set(row)!={'stage','start','end'}:
            raise ValueError('Expected stage, start and end')
        name,a,b=row['stage'],row['start'],row['end']
        if not isinstance(name,str) or not name.strip() or len(name)>90 or not name.isprintable():
            raise ValueError('Invalid label')
        if type(a)!=int or type(b)!=int or not 0<=a<b<=10**12:
            raise ValueError('Invalid interval')
        events.setdefault(a,[]).append((i,True))
        events.setdefault(b,[]).append((i,False))
    active=set()
    sole=[0]*len(rows)
    busy=work=peak=0
    last=first=min(events)
    for t in sorted(events):
        dt=t-last
        work+=dt*len(active)
        if active:busy+=dt
        if len(active)==1:sole[next(iter(active))]+=dt
        for i,on in events[t]:
            (active.add if on else active.remove)(i)
        peak=max(peak,len(active))
        last=t
    return dict(first=first,elapsed=last-first,work=work,busy=busy,idle=last-first-busy,peak=peak,sole=sole)

def unique(items):
    if len(dict(items))!=len(items):raise ValueError('Repeated JSON key')
    return dict(items)

def read(path):
    with regular(path) as f:raw=f.read(512001)
    if len(raw)>512000:raise ValueError('Input too large')
    return json.loads(raw.decode(),object_pairs_hook=unique)

def render(rows,m):
    src=Path(__file__).with_name('report.html').read_text(encoding='utf8')
    js=src.split('<script>')[1].split('</script>')[0]
    items=[]
    for r,v in zip(rows,m['sole']):
        a=r['start']-m['first']; b=r['end']-m['first']
        items.append(f'<label data-a="{a}" data-b="{b}"><input type="checkbox" checked><b>{html.escape(r["stage"])}</b><svg viewBox="0 0 1000 20" preserveAspectRatio="none" aria-hidden="true"><rect width="1000" height="20" fill="#e6e9ed"/><rect x="{1000*a/m["elapsed"]}" width="{1000*(b-a)/m["elapsed"]}" height="20" fill="#166765"/></svg><span>{b-a:,} ms · {v:,} alone</span></label>')
    return css(src).replace('@hash',base64.b64encode(hashlib.sha256(js.encode()).digest()).decode()).replace('@busy',str(m['busy'])).replace('@idle',str(m['idle'])).replace('@peak',str(m['peak'])).replace('@items',''.join(items))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path);p.add_argument('--html',type=Path);p.add_argument('--max-busy',type=int)
    a=p.parse_args()
    if a.max_busy is not None and a.max_busy<0:p.error('Budget cannot be negative')
    try:
        rows=read(a.input);m=measure(rows)
        if a.html:
            if a.html.suffix.lower()!='.html':p.error('Use a new .html file')
            doc=render(rows,m)
            with os.fdopen(os.open(a.html,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'w',encoding='utf8') as f:f.write(doc)
        print(json.dumps(m))
        return int(a.max_busy is not None and m['busy']>a.max_busy)
    except (OSError,ValueError,RecursionError) as e:p.error(type(e).__name__+' — check input or report destination')
if __name__=='__main__':sys.exit(main())
