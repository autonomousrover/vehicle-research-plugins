import copy
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
import shutil
import subprocess
from html.parser import HTMLParser
from urllib.parse import urlsplit

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'plugins/engineering-story/scripts'))


def fixture():
    registry={'nodes':[{'id':'simulation','title':'Battery simulation','status':'completed','evidence_kind':'simulation'},
                       {'id':'bench','title':'Bench measurements','status':'planned','evidence_kind':'planned'}], 'edges':[]}
    hierarchy={'schema_version':1,'output':'systems','milestones':[
        {'id':'product','title':'Finished rover','level':'product','parent':None,'order':0,'goal':'Demonstrate the agreed mission.',
         'acceptance':[{'id':'mission','criterion':'Integrated field mission meets declared limits.','minimum_evidence':'field','verdict':'pending','evidence':[],'rationale':'Not exercised.'}]},
        {'id':'energy','title':'Energy system','level':'system','parent':'product','order':1,'goal':'Support the mission energy envelope.',
         'acceptance':[{'id':'endurance','criterion':'Measured endurance and reserve meet the declared envelope.','minimum_evidence':'bench','verdict':'pending','evidence':[],'rationale':'Measurements needed.'}]}],
        'classifications':{name:{'kind':'evidence','milestones':['energy'],'rationale':'Energy acceptance input.'} for name in ['simulation','bench']}}
    return registry,hierarchy


class MilestoneTests(unittest.TestCase):
    def test_simulation_cannot_finish_energy_and_every_record_is_classified(self):
        from milestones import validate,assess
        registry,h=fixture();validate(registry,h)
        self.assertNotEqual(assess(registry,h)['energy']['status'],'complete')
        h['milestones'][1]['acceptance'][0].update(verdict='pass',evidence=['simulation'])
        with self.assertRaisesRegex(ValueError,'evidence'):validate(registry,h)
        _,h=fixture();del h['classifications']['bench']
        with self.assertRaisesRegex(ValueError,'classification'):validate(registry,h)

    def test_child_gates_and_evidence_are_required(self):
        from milestones import validate,assess
        r,h=fixture();r['nodes'][1].update(status='completed',evidence_kind='bench')
        h['milestones'][1]['acceptance'][0].update(verdict='pass',evidence=['bench'],rationale='Measured declared acceptance condition.')
        validate(r,h);states=assess(r,h)
        self.assertEqual(states['energy']['status'],'complete')
        self.assertNotEqual(states['product']['status'],'complete')
        for status in ['planned','failed','superseded']:
            r['nodes'][1]['status']=status
            with self.assertRaisesRegex(ValueError,'evidence'):validate(r,h)

    def test_dangling_hierarchy_and_ids_are_rejected(self):
        from milestones import validate
        r,h=fixture()
        for mutation in ['parent','duplicate','unknown','collision','level']:
            broken=copy.deepcopy(h)
            if mutation=='parent':broken['milestones'][1]['parent']='absent'
            if mutation=='duplicate':broken['milestones'].append(copy.deepcopy(broken['milestones'][1]))
            if mutation=='unknown':broken['classifications']['simulation']['milestones']=['missing']
            if mutation=='collision':broken['milestones'][1]['id']='simulation'
            if mutation=='level':broken['milestones'][1]['level']='product'
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):validate(r,broken)

    def test_reference_cannot_independently_pass_a_gate(self):
        from milestones import validate
        r,h=fixture();r['nodes'][1].update(status='completed',evidence_kind='bench')
        h['classifications']['bench']['kind']='reference'
        h['milestones'][1]['acceptance'][0].update(verdict='pass',evidence=['bench'])
        with self.assertRaisesRegex(ValueError,'evidence'):validate(r,h)

    def test_failed_gate_reopens_readiness(self):
        from milestones import assess
        r,h=fixture();h['milestones'][1]['acceptance'][0]['verdict']='fail'
        states=assess(r,h)
        self.assertEqual(states['energy']['status'],'blocked')
        self.assertEqual(states['product']['status'],'blocked')

    def test_reference_and_planned_work_do_not_advance_readiness(self):
        from milestones import assess
        r,h=fixture();h['classifications']['simulation']['kind']='reference'
        self.assertEqual(assess(r,h)['energy']['status'],'planned')

    def test_agent_install_refuses_existing_files(self):
        from milestones import install_agents
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);result=install_agents(root)
            self.assertEqual(len(result['installed_agents']),4)
            file=root/'.codex/agents/engineering_story_writer.toml';file.write_text('local edits')
            with self.assertRaises(ValueError):install_agents(root)
            self.assertEqual(file.read_text(),'local edits')

    def test_agent_install_cannot_follow_directory_symlink_outside_root(self):
        from milestones import install_agents
        with tempfile.TemporaryDirectory() as d:
            base=Path(d);root=base/'project';root.mkdir();outside=base/'outside';outside.mkdir()
            (root/'.codex').symlink_to(outside,target_is_directory=True)
            with self.assertRaises(ValueError):install_agents(root)
            self.assertEqual(list(outside.iterdir()),[])

    def test_milestone_ids_cannot_overwrite_navigation_pages(self):
        from milestones import validate
        for reserved in ['index','graph','evidence']:
            r,h=fixture();h['milestones'][1]['id']=reserved
            for c in h['classifications'].values():c['milestones']=[reserved]
            with self.subTest(reserved=reserved),self.assertRaises(ValueError):validate(r,h)

    def test_system_views_include_visual_evidence_and_reject_unsafe_paths(self):
        from milestones import validate
        from milestone_render import render
        r,h=fixture();h['milestones'][1]['views']=[{'label':'Energy plot','path':'figures/energy.png','kind':'image','description':'Recorded numerical model output.'}]
        validate(r,h)
        from milestones import assess
        page=render(r,h,{'name':'Example','output':'history'},assess(r,h))['energy.html'].decode()
        self.assertIn('<img src="../figures/energy.png"',page)
        self.assertIn('Recorded numerical model output.',page)
        h['milestones'][1]['views'][0]['path']='javascript:alert(1)'
        with self.assertRaises(ValueError):validate(r,h)

    def test_project_navigation_cannot_inject_html_attributes(self):
        from milestones import assess
        from milestone_render import render
        r,h=fixture()
        page=render(r,h,{'name':'Example','output':'history','home_page':'index.html" onmouseover="alert(1)'},assess(r,h))['index.html'].decode()
        self.assertNotIn(' onmouseover="',page)

    def test_example_milestone_links_resolve(self):
        from milestones import build
        class Links(HTMLParser):
            def __init__(self):super().__init__();self.links=[]
            def handle_starttag(self,tag,attrs):
                self.links += [value for key,value in attrs if key in {'href','src'} and value]
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'project'
            shutil.copytree(ROOT/'examples/crawler',root,ignore=shutil.ignore_patterns('research-site','milestones'))
            subprocess.run([sys.executable,str(ROOT/'plugins/research-workflow/scripts/research.py'),'--root',str(root),'build'],check=True,capture_output=True)
            build(root)
            for page in (root/'milestones').glob('*.html'):
                parser=Links();parser.feed(page.read_text())
                for href in parser.links:
                    url=urlsplit(href)
                    if url.scheme or not url.path:continue
                    self.assertTrue((page.parent/url.path).is_file(),f'{page.name}: {href}')

    def test_build_is_deterministic_and_preserves_unrelated_files(self):
        from milestones import build
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'research').mkdir();r,h=fixture()
            (root/'research/registry.json').write_text(json.dumps(r));(root/'research/hierarchy.json').write_text(json.dumps(h))
            (root/'research/project.json').write_text(json.dumps({'output':'history','name':'Example'}))
            build(root);output=root/'systems'
            user=output/'notes 2.txt';user.write_text('user copy')
            original=(root/'research/registry.json').read_bytes()
            snapshot={str(p.relative_to(output)):p.read_bytes() for p in output.rglob('*') if p.is_file()}
            build(root);build(root,check=True)
            self.assertEqual(snapshot,{str(p.relative_to(output)):p.read_bytes() for p in output.rglob('*') if p.is_file()})
            self.assertEqual((root/'research/registry.json').read_bytes(),original)
            self.assertIn('Energy system',(output/'index.html').read_text())
            graph=json.loads((output/'graph.json').read_text())
            self.assertTrue(any(e['relation']=='supports' for e in graph['support_edges']))
            self.assertTrue(any(e['relation']=='part_of' for e in graph['hierarchy_edges']))
            h['output']='research';(root/'research/hierarchy.json').write_text(json.dumps(h))
            with self.assertRaises(ValueError):build(root)


if __name__=='__main__':unittest.main()
