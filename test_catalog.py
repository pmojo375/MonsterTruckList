import json
import unittest
from refresh_catalog import ROOT, PAT, merge

class CatalogTests(unittest.TestCase):
    def test_legacy_ids(self):
        rows = json.loads(PAT.search((ROOT/'index.html').read_text(encoding='utf-8'))[2])
        ids = {r['id'] for r in rows}
        self.assertEqual(len(ids),len(rows))
        self.assertGreaterEqual(len(rows),964)
        state = json.loads((ROOT/'state.json').read_text())
        self.assertTrue(set(state).issubset(ids))
        self.assertIn('2025_fire_ice_dragon_zombie',ids)

    def test_existing_and_new_variants(self):
        rows = [{'id':'old','year':2026,'image':'images/2026/SM-2026%20Grave%20Digger.jpg',
                 'gallery':['images/2026/old-angle.jpg'],'metadata':{'rim_color':'purple'}}]
        page = 'https://brianzpatton.com/SpinMaster/2026/index.html'
        releases = {'sm-2026 grave digger.jpg': (page.replace('index.html','SM-2026%20Grave%20Digger.jpg'),'Grave Digger','Original'),
                    'sm-2026 grave digger b.jpg': (page.replace('index.html','SM-2026%20Grave%20Digger%20B.jpg'),'Grave Digger','Variant')}
        self.assertEqual(merge(rows,2026,releases,page),1)
        self.assertEqual(merge(rows,2026,releases,page),0)
        self.assertEqual(rows[0]['id'],'old')
        self.assertEqual(rows[0]['metadata']['rim_color'],'purple')
        self.assertIn('images/2026/old-angle.jpg',rows[0]['gallery'])

    def test_placeholder(self):
        rows = [{'id':'2025_fire_ice_dragon_zombie','year':2025,'image':None,'gallery':[]}]
        page = 'https://brianzpatton.com/SpinMaster/2025/index.html'
        releases = {'sm-2025 fire ice.jpg': (page.replace('index.html','SM-2025%20Fire%20Ice.jpg'),'Fire & Ice','Fire & Ice Dragon Zombie')}
        self.assertEqual(merge(rows,2025,releases,page),0)
        self.assertEqual(rows[0]['id'],'2025_fire_ice_dragon_zombie')
        self.assertIsNotNone(rows[0]['image'])

if __name__ == '__main__':
    unittest.main()
