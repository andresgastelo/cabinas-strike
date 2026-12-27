import unittest
from walk import NAME, trace


def way(i, coords, name=NAME):
    return dict(type='way', id=i, tags=dict(name=name, highway='residential'),
                geometry=[dict(lat=y, lon=x) for x,y in coords])


class Route(unittest.TestCase):
    def test_reversed(self):
        a = way(10, [(2,0),(1,0)])
        b = way(11, [(0,0),(1,0)])
        route, length = trace([a,b])
        self.assertEqual(trace([a,b]), trace([b,a]))
        self.assertEqual([p['next_way'] for p in route], [11,10,None])
        self.assertEqual([p['lon'] for p in route], [0,1,2])
        self.assertAlmostEqual(route[1]['meters'], length/2, places=2)

    def test_vertex_only(self):
        road = way(1, [(0,0),(1,0),(2,0)])
        bridge = way(2, [(1,-1),(1,0)], 'Overpass')
        bridge['tags'].update(bridge='yes',layer='1')
        crossing = way(3, [(1,-1),(1,1)], 'No shared vertex')
        near = way(4, [(1,0.0000001),(1,1)], 'Offset')
        route, _ = trace([road,bridge,crossing,near])
        self.assertEqual([c['way'] for c in route[1]['candidates']], [2])
        self.assertEqual(route[1]['candidates'][0]['layer'], '1')

    def test_ambiguous(self):
        main = way(1, [(0,0),(1,0),(2,0)])
        for other in [[(1,0),(0,0)], [(1,0),(1,1)], [(3,0),(3,0)],
                      [(4,0),(5,0)], [(3,0),(3,1),(4,0),(3,0)]]:
            with self.subTest(other=other), self.assertRaises(ValueError):
                trace([main,way(2,other)])
