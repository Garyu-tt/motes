import unittest
from plugins.voxel_anatomy import Volume, demo

class VoxelTests(unittest.TestCase):
    def test_collision_is_atomic(self):
        v=Volume((4,4,4)); v.place("organ",[(1,1,1)])
        with self.assertRaises(ValueError): v.place("other",[(0,0,0),(1,1,1)])
        self.assertEqual(v.cells,{(1,1,1):"organ"})

    def test_route_and_damage(self):
        v,path=demo()
        self.assertEqual(path[0],(1,4,2))
        self.assertEqual(path[-1],(10,2,2))
        for a,b in zip(path,path[1:]):
            self.assertEqual(sum(abs(x-y) for x,y in zip(a,b)),1)
        self.assertTrue(all(v.cells[p]=="nerve" for p in path))
        self.assertEqual(sum(t=="organ_a" for t in v.cells.values()),48)
        p=path[len(path)//2]
        self.assertEqual(v.damage([p]),{p:"nerve"})
        self.assertNotIn(p,v.cells)

    def test_blocked_route(self):
        v=Volume((3,1,1)); v.place("organ",[(1,0,0)])
        with self.assertRaises(ValueError): v.route("nerve",(0,0,0),(2,0,0))
        self.assertEqual(len(v.cells),1)
