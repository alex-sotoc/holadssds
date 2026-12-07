import sys, unittest
sys.path.insert(0,'src')
from model import change, valid, payload
class Tests(unittest.TestCase):
    def test_cards(self):
        for g in [0,1,99]:
            for y in range(3):
                for r in range(2):
                    v=[g,y,r]
                    if valid(v):
                        for a in ['plus','minus','yellow1','yellow2','red']: self.assertTrue(valid(change(v,a)))
        self.assertEqual(change([0,1,0],'yellow2'),[0,2,0])
        self.assertEqual(change([0,2,0],'red'),[0,2,0])
    def test_payload(self):
        m=dict(id_partido='P025',local='E04',visitante='E02');p=[dict(id_jugador='J1',id_equipo='E04',suspendido=False),dict(id_jugador='J2',id_equipo='E02',suspendido=False)]
        d=payload(m,p,{'J1':[2,1,0],'J2':[1,0,1]});self.assertEqual((d['goles_local'],d['goles_visitante']),(2,1));self.assertEqual(len(d['incidencias']),2)
        self.assertEqual(payload(m,p,{'J1':[0,0,0],'J2':[0,0,0]})['incidencias'],[])
        p[0]['suspendido']=True
        with self.assertRaises(ValueError):payload(m,p,{'J1':[1,0,0],'J2':[0,0,0]})
if __name__=='__main__':unittest.main()
