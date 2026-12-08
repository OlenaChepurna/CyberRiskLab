import unittest, itertools, random, tempfile
from datetime import date,timedelta
from pathlib import Path
from core import *
class TestKernel(unittest.TestCase):
    def test_exact(self):
        # Small artificial cases ONLY for algorithm regression tests, not research data.
        rng=random.Random(738); t=date(2026,1,9);H=3
        for _ in range(60):
            jobs={str(i):(t-timedelta(days=2),t+timedelta(days=rng.randint(-2,4)),bool(rng.randrange(2))) for i in range(4)}
            b=rng.randrange(3);k=rng.randrange(4);rmax=2;lim=rng.randrange(3)
            best=None; valid=set()
            for assignment in itertools.product(range(H+1),repeat=len(jobs)):
                use=[max(0,assignment.count(h)-b) for h in range(H)]
                if sum(use)>k or use[0]>lim or max(use)>rmax:continue
                m=T=E=0
                for ep,h in zip(sorted(jobs),assignment):
                    _,due,missed=jobs[ep];late=sum(t+timedelta(days=q)>=due for q in range(h))
                    m+=bool(late and not missed);T+=late;E+=h
                score=(m,T,E,sum(use));first=tuple(ep for ep,h in zip(sorted(jobs),assignment) if h==0)
                if best is None or score<best:best=score;valid={first}
                elif score==best:valid.add(first)
            self.assertIn(tuple(optimize(jobs,t,b,k,rmax,lim)),valid)
    def test_data(self):
        p=Path(__file__).parent/'data'/'03_02_KEV_catalogue_events.csv';e=load_events(p)
        self.assertEqual(len(e),1843)
        for b,k,r in [(0,0,0),(1,3,2),(2,7,1)]:
            for x in compare(e,date(2025,2,3),date(2025,3,2),b,k,r):
                self.assertEqual(x['arrivals'],x['completed']+x['cancelled']+x['remaining'])
                self.assertEqual(x['overdue_days'],sum(z['overdue'] for z in x['trace']))
                self.assertEqual(x['exposure_days'],sum(z['backlog'] for z in x['trace']))
                self.assertEqual(len({z['episode'] for z in x['decisions']}),x['completed'])
                for i in range(0,len(x['trace']),7):self.assertLessEqual(sum(z['reserve_used'] for z in x['trace'][i:i+7]),k)
                self.assertTrue(all(z['arrival']<=z['day'] for z in x['decisions']))
    def test_export(self):
        p=Path(__file__).parent/'data'/'03_02_KEV_catalogue_events.csv';e=load_events(p)
        r=compare(e,date(2025,2,3),date(2025,2,9),1,3,2)
        with tempfile.TemporaryDirectory() as f:
            export_results(f,r,{'test':True},p)
            j=json.loads((Path(f)/'manifest.json').read_text())
            self.assertEqual(j['source_sha256'],digest(p));self.assertEqual(len(j['summary']),4)
if __name__=='__main__':unittest.main(verbosity=2)
