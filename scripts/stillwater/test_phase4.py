import copy
import json
import pathlib
import tempfile
import unittest
from phase4 import draw_budget, stair_check, source_catalogue, far_shells
from look_lint import read_glb


class Phase4Tests(unittest.TestCase):
    def test_recorded_stair_limits_and_presence(self):
        spec=dict(floor_height_m=3.4,risers=18,tread_m=.254,width_m=1.,railing_present=True)
        self.assertEqual(stair_check(spec)['verdict'],'PASS')
        self.assertAlmostEqual(stair_check(spec)['measured_riser_m'],.18888888888888888)
        self.assertIn('0.212500000',stair_check(dict(spec,risers=16))['errors'][0])
        self.assertEqual(stair_check(dict(spec,railing_present=False))['verdict'],'FAIL')
        self.assertEqual(stair_check(dict(spec,tread_m=.253))['verdict'],'FAIL')
        for value in [0,-1,float('nan'),float('inf')]:
            with self.assertRaises(ValueError): stair_check(dict(spec,floor_height_m=value))

    def test_budget_grouping_overflow_and_unknown(self):
        scene=dict(budget=2,pieces=[dict(id='a',merged_group='block',materials=['wood','glass']),dict(id='b',merged_group='block',materials=['wood'])])
        self.assertEqual(draw_budget(scene)['estimated_calls'],2)
        self.assertEqual(draw_budget(scene)['verdict'],'PASS')
        self.assertEqual(draw_budget(dict(scene,budget=1))['verdict'],'FAIL')
        unmerged=copy.deepcopy(scene);del unmerged['pieces'][1]['merged_group']
        self.assertEqual(draw_budget(unmerged)['estimated_calls'],3)
        unknown=dict(budget=20,pieces=[dict(id='unknown')])
        self.assertEqual(draw_budget(unknown)['verdict'],'INCOMPLETE')
        self.assertIsNone(draw_budget(unknown)['estimated_calls'])
        with self.assertRaises(ValueError): draw_budget(dict(scene,pieces=[dict(id='x'),dict(id='x')]))

    def test_skips_are_explicit(self):
        manifest=source_catalogue()
        self.assertEqual(len(manifest['units']),14)
        self.assertEqual(sum(bool(u['missing']) for u in manifest['units']),2)
        self.assertTrue(all(u.get('kind') for u in manifest['units'] if not u['missing']))
        self.assertEqual(manifest['available_kit']['H2-front-steps']['count'],4)

    def test_synthetic_far_shell_pipeline_is_not_citygen_proof(self):
        with tempfile.TemporaryDirectory() as folder:
            p=pathlib.Path(folder)
            # Pure software fixture, explicitly not claimed as sourced house/lot dimensions.
            features=[dict(type='Feature',properties=dict(block='fixture'),geometry=dict(type='Polygon',coordinates=[[[x,0],[x+2,0],[x+2,3],[x,3],[x,0]]])) for x in [0,5]]
            (p/'fixture.json').write_text(json.dumps(dict(type='FeatureCollection',features=features)))
            config=dict(coordinate_units='metres',footprints='fixture.json',block_property='block',block_value='fixture',height_m=3.4,height_source='BUILD_LOG H2 floor-to-floor; synthetic software test only',era='1940s',seed='test')
            result=far_shells(config,p/'fixture.glb',p)
            self.assertEqual(result['lot_count'],2)
            self.assertEqual(result['shell_count'],2)
            self.assertTrue(result['closed_edges'])
            self.assertEqual(result['verdict'],'PASS')
            doc,_=read_glb(p/'fixture.glb')
            self.assertEqual(len(doc['meshes']),1)
            self.assertEqual(len(doc['materials']),1)
            with self.assertRaises(ValueError): far_shells(dict(config,coordinate_units='degrees'),p/'bad.glb',p)


if __name__=='__main__': unittest.main()
