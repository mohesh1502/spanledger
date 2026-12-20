import os,hashlib,base64
import unittest,tempfile,subprocess,sys,random
from pathlib import Path
from spanledger import measure,read,render
ROOT=Path(__file__).resolve().parent
def r(a,b,n='Step'):return dict(stage=n,start=a,end=b)
class Tests(unittest.TestCase):
 def test_parallel(self):self.assertEqual(measure([r(0,6),r(2,8)])['sole'],[2,2])
 def test_gap(self):self.assertEqual(measure([r(10,12),r(14,20)])['idle'],2)
 def test_boundary(self):self.assertEqual(measure([r(0,5),r(5,10)])['peak'],1)
 def test_nested(self):self.assertEqual(measure([r(1,9),r(2,4)])['sole'],[6,0])
 def test_duplicates(self):self.assertEqual(measure([r(1,2)]*2)['busy'],1)
 def test_escape(self):
  rows=[r(1,4,'</script><img>')]
  self.assertNotIn('<img>',render(rows,measure(rows)))
 def test_oracle(self):
  g=random.Random(4)
  for _ in range(200):
   rows=[r(i,g.randrange(i+1,41)) for i in g.choices(range(40),k=8)]
   m=measure(rows); sets=[set(range(x['start'],x['end'])) for x in rows]
   self.assertEqual(m['work'],sum(map(len,sets)))
   self.assertEqual(m['peak'],max(sum(t in s for s in sets) for t in range(40)))
   self.assertEqual(m['elapsed'],max(set.union(*sets))-min(set.union(*sets))+1)
   self.assertEqual(m['idle'],m['elapsed']-len(set.union(*sets)))
   self.assertEqual(m['busy'],len(set.union(*sets)))
   self.assertEqual(m['sole'],[len(s-set().union(*(sets[:i]+sets[i+1:]))) for i,s in enumerate(sets)])
 def test_cli(self):
  with tempfile.TemporaryDirectory() as d:
   f=Path(d)/'report.html'
   def run(n):return subprocess.run([sys.executable,'-B',ROOT/'spanledger.py',ROOT/'example.json','--max-busy',str(n),'--html',f],capture_output=True).returncode
   self.assertEqual(run(10400),0);self.assertEqual(run(0),2);f.unlink();self.assertEqual(run(10399),1)
 def test_dup_key(self):
  with tempfile.TemporaryDirectory() as d:
   f=Path(d)/'test';f.write_text('{"a":1,"a":2}');self.assertRaises(ValueError,read,f)
for i,x in enumerate([[],{},[None],[r(0,0)],[r(0,1,'')],[r(1,2,'a\nb')],[r(False,1)],[r(4,2)],[r(-1,5)],[r(0,1.1)],[r(0,1)]*1001,[r(0,10**13)],[dict(r(0,1),x=1)]]):
 setattr(Tests,'test_bad_'+str(i),lambda self,x=x:self.assertRaises(ValueError,measure,x))
class Safety(unittest.TestCase):
 def setUp(self):
  d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.p=Path(d.name)/'report.HTML'
 def cli(self,*args):
  return subprocess.run([sys.executable,'-B',ROOT/'spanledger.py',ROOT/'example.json',*args],capture_output=True,timeout=4).returncode
 def test_perms(self):
  self.assertEqual(self.cli('--html',self.p),0);self.assertEqual(self.p.stat().st_mode&0o777,0o600)
 def test_keep(self):
  self.p.write_bytes(b'keep');self.assertEqual(self.cli('--html',self.p),2);self.assertEqual(self.p.read_bytes(),b'keep')
 def test_suffix(self):self.assertEqual(self.cli('--html',self.p.with_suffix('.csv')),2)
 def test_budget(self):self.assertEqual(self.cli('--max-busy','-1'),2)
 def test_fifo(self):
  os.mkfifo(self.p);self.assertRaises(ValueError,read,self.p)
 def test_link(self):
  self.p.symlink_to(ROOT/'example.json');self.assertRaises(OSError,read,self.p)
 def test_size(self):
  self.p.write_bytes(b'[]'+b' '*511999);self.assertRaises(ValueError,read,self.p)
 def test_hash(self):
  rows=[r(1,4)];doc=render(rows,measure(rows))
  for tag in ['script','style']:
   b=doc.split('<'+tag+'>')[1].split('</'+tag+'>')[0].encode()
   self.assertIn('sha256-'+base64.b64encode(hashlib.sha256(b).digest()).decode(),doc)
