import json
import math
import unittest
from placement import check, footprint, swing_overlap, aisle_width, ROOT

class PlacementTests(unittest.TestCase):
    def fixture(self,name):
        return json.loads((ROOT/'library/stillwater/fixtures'/name).read_text())

    def test_door_fail_clear_and_measurements(self):
        blocked=check(self.fixture('door-blocked.json'))
        self.assertEqual(blocked['verdict'],'FAIL')
        self.assertAlmostEqual(blocked['findings'][0]['radial_overlap_m'],.65)
        self.assertEqual(blocked['findings'][0]['piece'],'dresser-1')
        self.assertAlmostEqual(blocked['findings'][1]['overlap_m2'],.425)
        self.assertEqual(check(self.fixture('door-clear.json'))['verdict'],'PASS')

    def test_narrow_rule_citations(self):
        report=check(self.fixture('walkway-narrow.json'))
        rows={r.get('rule'):r for r in report['measurements'] if r['kind']=='layout'}
        self.assertAlmostEqual(rows['living-walkway']['measured_m'],.8)
        self.assertEqual(rows['work-aisle-one-cook']['minimum_m'],1.07)
        self.assertIn('NKBA G6',rows['work-aisle-one-cook']['citation'])

    def test_sector_quadrant_clockwise_and_tangency(self):
        door=dict(hinge_m=[0,0],closed_deg=90,swing_deg=-90)
        self.assertEqual(swing_overlap([[-.5,-.5],[-.2,-.5],[-.2,-.2],[-.5,-.2]],door),0)
        self.assertEqual(swing_overlap([[.9,.1],[1,.1],[1,.2],[.9,.2]],door),0)
        self.assertGreater(swing_overlap([[.1,.1],[.2,.1],[.2,.2],[.1,.2]],door),0)
        door.update(closed_deg=170,swing_deg=30)
        self.assertGreater(swing_overlap([[-.4,-.02],[-.2,-.02],[-.2,.02],[-.4,.02]],door),0)

    def test_rotated_library_footprint(self):
        p=footprint(dict(piece='dresser',position_m=[1,1],rotation_deg=90))
        self.assertAlmostEqual(max(v[0] for v in p)-min(v[0] for v in p),.5)
        self.assertAlmostEqual(max(v[1] for v in p)-min(v[1] for v in p),1.5)

    def test_route_crossing_and_outside(self):
        scene=self.fixture('walkway-narrow.json');scene['routes'][0]['points_m']=[[0,1.6],[2,1],[4,1.6]]
        self.assertEqual(next(r for r in check(scene)['measurements'] if r['kind']=='walk-path')['measured_width_m'],0)
        scene['routes'][0]['points_m']=[[0,1.6],[4,1.6]]
        scene['pieces'][0]['position_m']=[2,-1]
        self.assertEqual(check(scene)['findings'][0]['kind'],'outside-room')

    def test_nonfinite_unknown_rule_and_missing_route(self):
        scene=self.fixture('door-clear.json');scene['pieces'][0]['rotation_deg']=math.nan
        with self.assertRaises(ValueError): check(scene)
        scene=self.fixture('walkway-narrow.json');scene['layout_checks'][0]['rule']='invented-ADA'
        with self.assertRaises(ValueError): check(scene)
        scene=self.fixture('walkway-narrow.json');scene['routes']=[];scene['layout_checks']=[]
        self.assertTrue(any('no authored route' in r for r in check(scene)['uncovered']))

    def test_fixture_stand_and_contacts(self):
        scene=self.fixture('door-clear.json')
        scene['fixtures']=[dict(id='sink',footprint=[[2,3.2],[3,3.2],[3,3.5],[2,3.5]],stand_zone=[[2,2],[3,2],[3,3.2],[2,3.2]])]
        report=check(scene)
        self.assertTrue(any(r['kind']=='stand-zone' and r['owner']=='sink' for r in report['findings']))

    def test_aisle_measures_gap_when_route_is_off_centre(self):
        room=[[0,0],[4,0],[4,2],[0,2]]
        self.assertAlmostEqual(aisle_width([[0,.6],[4,.6]],room,{})[0],2)

    def test_knee_under_table_and_leg_obstruction(self):
        scene=dict(room=[[0,0],[4,0],[4,4],[0,4]],pieces=[dict(id='table',piece='dining-table',position_m=[2,2])],layout_checks=[dict(rule='dining-knee-depth',segment_m=[[1.8,1.1,.6],[1.8,1.56,.6]])])
        self.assertTrue(check(scene)['measurements'][0]['passed'])
        scene['layout_checks'][0]['segment_m']=[[1.45,1.1,.6],[1.45,1.56,.6]]
        self.assertFalse(check(scene)['measurements'][0]['passed'])

if __name__=='__main__': unittest.main()
