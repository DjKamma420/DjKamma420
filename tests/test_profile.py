"""Public-profile rendering and exclusion regressions; no API call or credentials."""
import json
from pathlib import Path
import tempfile
import unittest
from urllib.error import HTTPError, URLError
from unittest.mock import patch
import xml.etree.ElementTree as ET
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import refresh as profile
from drawing import timeline,hero,mobile_timeline,push_date,local_today,materialize
from datetime import date,datetime,timedelta,timezone


def fixture(c):
    return {"id":c["id"],"name":c["name"],"full_name":f"DjKamma420/{c['name']}",
            "html_url":f"https://github.com/DjKamma420/{c['name']}","private":False,
            "visibility":"public","archived":False,"disabled":False,"fork":False,
            "owner":{"login":"DjKamma420","id":320271127},"stargazers_count":1,
            "language":"JavaScript" if c["drawing"]=="grid" else "Java",
            "pushed_at":"2026-12-17T00:30:59Z","description":"MUST-NOT-BE-PUBLISHED",
            "homepage":"https://not-approved.invalid","topics":["MUST-NOT-BE-PUBLISHED"]}


class ProfileTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        (self.root/'projects.json').write_text(json.dumps([{'name':'PublicOne','id':101,'caption':'Example one.','drawing':'grid'}, {'name':'PublicTwo','id':202,'caption':'Example two.','drawing':'cube'}]))
        self.approved=profile.read_approval(self.root/'projects.json')
        self.assets=self.root/'assets'/'crimson-cad'

    def all_output(self):
        return '\n'.join(p.read_text() for p in [self.root/'README.md',*sorted(self.assets.glob('*.svg'))])

    def test_only_exact_approved_sources_and_fields_are_rendered(self):
        calls=[]
        def read(c):
            calls.append(c['id']);return fixture(c)
        rows,n=profile.refresh(self.root,read)
        self.assertEqual(calls,[v['id'] for v in self.approved]);self.assertEqual(n,0)
        self.assertEqual(len(rows),len(calls))
        doc=self.all_output()
        self.assertNotIn('MUST-NOT-BE-PUBLISHED',doc);self.assertNotIn('not-approved.invalid',doc)
        for i,v in enumerate(rows,1):
            self.assertIn(f"https://github.com/DjKamma420/{v['name']}",doc)
            self.assertTrue((self.assets/f'record-{i:02d}.svg').exists())
        for p in self.assets.glob('*.svg'):ET.parse(p)

    def test_changed_public_metadata_updates_card_and_accessible_text(self):
        profile.refresh(self.root,fixture);before=self.all_output()
        def changed(c):
            d=fixture(c)
            if c==self.approved[0]:
                d.update(stargazers_count=17,language='Rust',pushed_at='2026-12-23T12:15:00Z')
            return d
        profile.refresh(self.root,changed);after=self.all_output()
        self.assertNotEqual(before,after)
        self.assertIn('17 stars · last push 2026-12-23 (Berlin date)',after)
        self.assertIn('Rust', (self.assets/'record-01.svg').read_text())
        self.assertIn('2026-12-23',(self.assets/'record-01.svg').read_text())

    def test_rejects_private_archived_moved_recreated_or_unverified_identity(self):
        c=self.approved[0]
        for delta in [{"private":True},{"visibility":"internal"},{"archived":True},{"disabled":True},{"fork":True},
                      {"id":c["id"]+1},{"id":True},{"name":"Changed"},{"full_name":"Other/Changed"},{"html_url":"https://not-approved.invalid"},
                      {"owner":{"login":"DjKamma420","id":1}},{"private":None},{"archived":None},{"stargazers_count":True},
                      {"stargazers_count":-1},{"pushed_at":"unverified"},{"pushed_at":"2999-01-02T00:00:00Z"}]:
            with self.subTest(field=next(iter(delta))), self.assertRaises(ValueError): profile.validated(c,{**fixture(c),**delta})

    def test_transient_fetch_failure_preserves_last_confirmed_snapshot(self):
        profile.refresh(self.root,fixture);before=self.all_output()
        def lost(c):
            if c==self.approved[0]:raise URLError('test outage')
            return fixture(c)
        with self.assertRaises(profile.RefreshUnavailable):profile.refresh(self.root,lost)
        self.assertEqual(self.all_output(),before)
        def rate_limited(c):raise HTTPError('https://api.github.com',429,'limit',None,None)
        with self.assertRaises(profile.RefreshUnavailable):profile.refresh(self.root,rate_limited)
        self.assertEqual(self.all_output(),before)
        def incomplete(c):return {**fixture(c),'visibility':None}
        with self.assertRaises(profile.RefreshUnavailable):profile.refresh(self.root,incomplete)
        self.assertEqual(self.all_output(),before)

    def test_confirmed_omission_removes_stale_card_and_link(self):
        profile.refresh(self.root,fixture)
        def gone(c):
            if c==self.approved[0]:raise profile.RepositoryOmitted('confirmed gone')
            return fixture(c)
        rows,n=profile.refresh(self.root,gone)
        self.assertEqual(n,1);self.assertNotIn(self.approved[0]['name'],self.all_output())
        self.assertIn(self.approved[1]['name'],self.all_output());self.assertEqual(len(list(self.assets.glob('record-*.svg'))),1)

    def test_public_fetch_classifies_confirmed_http_omission(self):
        c=self.approved[0]
        for code in (301,302,404,410,429,503):
            with self.subTest(code=code):
                with patch.object(profile,'build_opener') as builder:
                    builder.return_value.open.side_effect=HTTPError('https://api.github.com',code,'test',None,None)
                    expected=profile.RepositoryOmitted if code in (301,302,404,410) else HTTPError
                    with self.assertRaises(expected):profile.fetch(c)

    def test_empty_and_changed_allowlist_regenerates_without_guessing(self):
        profile.refresh(self.root,fixture)
        (self.root/'projects.json').write_text('[]')
        profile.refresh(self.root,lambda c:self.fail('Unexpected request'))
        self.assertFalse(list(self.assets.glob('record-*.svg')))
        self.assertIn('No approved public repository',(self.root/'README.md').read_text())
        self.assertNotIn(self.approved[0]['name'],self.all_output())

    def test_repeated_input_is_byte_identical(self):
        profile.refresh(self.root,fixture);before=self.all_output()
        profile.refresh(self.root,fixture);self.assertEqual(before,self.all_output())

    def test_new_opt_in_record_needs_no_markdown_or_drawing_changes(self):
        extra={'name':'SampleOptIn','id':123,'caption':'Example public project.','drawing':'cube'}
        (self.root/'projects.json').write_text(json.dumps(self.approved+[extra]))
        profile.refresh(self.root,fixture)
        self.assertIn('SampleOptIn',(self.assets/'record-03.svg').read_text());self.assertIn('>3</text>',(self.assets/'identity.svg').read_text())

    def test_untrusted_or_unapproved_strings_do_not_become_links(self):
        c=self.approved[0];row=profile.validated(c,{**fixture(c),'language':'<a href="unapproved">X</a>'})
        self.assertIsNone(row['language'])
        for bad in [{**c,'name':'../other'},{**c,'name':'x?query'},{**c,'caption':'bad@address.example'},c]:
            records=[c,bad] if bad==c else [bad]
            (self.root/'projects.json').write_text(json.dumps(records))
            with self.assertRaises(ValueError):profile.read_approval(self.root/'projects.json')

    def test_register_aggregates_same_day_without_inventing_contributions(self):
        rows=[profile.validated(c,fixture(c)) for c in self.approved]
        xml=ET.fromstring(timeline(rows,date(2026,12,26)));ns={'s':'http://www.w3.org/2000/svg'}
        labels=[e.text for e in xml.findall('s:text',ns)]
        self.assertIn(str(len(rows)),labels);self.assertIn('LAST PUSH PER FEATURED REPO',labels)

    def test_map_marks_exact_validated_days_without_filling_unknown_days(self):
        rows=[profile.validated(c,{**fixture(c),'pushed_at':t}) for c,t in zip(self.approved,['2026-11-03T11:00:00Z','2026-12-17T13:00:00Z'])]
        xml=ET.fromstring(timeline(rows,date(2026,12,26)));ns={'s':'http://www.w3.org/2000/svg'}
        marks=[e for e in xml.findall('s:rect',ns) if e.get('fill')=='#ffc5ae' and float(e.get('y'))<230]
        unmarked=[e for e in xml.findall('s:rect',ns) if e.get('fill')=='none' and e.get('stroke')=='#af7774' and float(e.get('y'))<230]
        self.assertEqual(len(marks),2)
        self.assertEqual(len(unmarked),361)  # Saturday, no future Sunday slot
        start=date(2025,12,29)
        expected=[]
        for d in (date(2026,11,3),date(2026,12,17)):
            days=(d-start).days
            expected.append((round(65+(days//7)*17.7,2),98+(days%7)*17))
        self.assertEqual([(float(e.get('x')),int(e.get('y'))) for e in marks],expected)

    def test_hero_uses_only_validated_project_count_stars_and_language(self):
        data=[profile.validated(c,{**fixture(c),'stargazers_count':n}) for c,n in zip(self.approved,[5,9])]
        ns={'s':'http://www.w3.org/2000/svg'}
        labels=[e.text for e in ET.fromstring(hero(data)).findall('s:text',ns)]
        self.assertIn('14',labels)
        self.assertIn('2',labels)
        self.assertIn('JavaScript · Java',labels)
        empty=[e.text for e in ET.fromstring(hero([])).findall('s:text',ns)]
        self.assertIn('0',empty)
        self.assertIn('Not reported',empty)
        self.assertNotIn('14',empty)

    def test_animated_drawings_include_static_fallback_and_reduced_motion_style(self):
        profile.refresh(self.root,fixture)
        ns={'s':'http://www.w3.org/2000/svg'}
        for name in ('identity.svg','identity-mobile.svg','record-01.svg','record-02.svg','push-register.svg','push-register-mobile.svg'):
            document=(self.assets/name).read_text()
            tree=ET.fromstring(document)
            animated=tree.findall('.//s:animate',ns)+tree.findall('.//s:animateTransform',ns)
            self.assertTrue(animated,name)
            self.assertTrue(all(float(e.get('dur').removesuffix('s'))>=8 for e in animated))
            self.assertIn('prefers-reduced-motion',document)
            self.assertNotIn('<script',document)
            self.assertTrue(tree.findall('s:text',ns),name)
        hero_doc=ET.fromstring((self.assets/'identity.svg').read_text())
        self.assertEqual(len(hero_doc.findall('.//s:animateTransform',ns)),1)
        self.assertNotIn('NOISE → SIGNAL → FORM',(self.assets/'identity.svg').read_text())

    def test_berlin_winter_and_summer_midnight_rollover(self):
        for old,new,end in ((datetime(2026,12,25,22,59,tzinfo=timezone.utc),datetime(2026,12,25,23,0,tzinfo=timezone.utc),date(2026,12,26)),
                            (datetime(2026,7,1,21,59,tzinfo=timezone.utc),datetime(2026,7,1,22,0,tzinfo=timezone.utc),date(2026,7,2))):
            self.assertEqual(local_today(old),end-timedelta(days=1))
            self.assertEqual(local_today(new),end)
            self.assertEqual(push_date({'pushed':new}),end)

    def test_calendar_advances_with_actual_day_and_shows_no_future_cells(self):
        rows=[profile.validated(c,fixture(c)) for c in self.approved]
        ns={'s':'http://www.w3.org/2000/svg'}
        for day in (date(2026,12,26),date(2026,12,27),date(2026,12,28)):
            root=ET.fromstring(timeline(rows,day))
            cells=[e for e in root.findall('s:rect',ns) if e.get('width')=='13.0']
            self.assertEqual(len(cells),358+day.weekday())
            self.assertIn(day.isoformat(),[e.text for e in root.findall('s:text',ns)])
        start=timeline(rows,date(2026,12,26));future=timeline(rows,date(2026,12,27))
        self.assertNotEqual(start,future)

    def test_compact_sources_and_same_real_map_marks(self):
        rows=[profile.validated(c,fixture(c)) for c in self.approved]
        day=date(2026,12,26)
        materialize(rows,self.root,day)
        src=(self.root/'README.md').read_text()
        ns={'s':'http://www.w3.org/2000/svg'}
        for name in ('identity','badges','section-a','section-b','push-register'):
            self.assertIn(f'srcset="./assets/crimson-cad/{name}.svg"',src)
            self.assertIn(f'src="./assets/crimson-cad/{name}-mobile.svg"',src)
            self.assertEqual(ET.parse(self.assets/f'{name}-mobile.svg').getroot().get('width'),'506')
        compact=ET.fromstring(mobile_timeline(rows,day))
        marks=[e for e in compact.findall('s:rect',ns) if e.get('fill')=='#ffc5ae' and e.get('width')=='12.4']
        self.assertEqual(len(marks),1)
        self.assertIn('2',[e.text for e in compact.findall('s:text',ns)])
        self.assertIn('2026-12-26',[e.text for e in compact.findall('s:text',ns)])

    def test_single_botanical_receptacle_and_leading_orbit_dot(self):
        doc=ET.fromstring(hero([profile.validated(self.approved[0],fixture(self.approved[0]))]))
        ns={'s':'http://www.w3.org/2000/svg'}
        plant=next(g for g in doc.findall('s:g',ns) if g.get('transform')=='translate(767 279) scale(0.99)')
        center=[e for e in plant.findall('s:circle',ns) if e.get('cx')=='0' and e.get('cy')=='0']
        self.assertEqual(len(center),1)
        self.assertTrue(any(e.get('d','').startswith('M-6 -3') for e in plant.findall('s:path',ns)))
        self.assertEqual(len([v for v in plant.findall('s:path',ns) if v.get('d','').endswith('Z')]),7) # stem + six tepals
        orbit=next(g for g in doc.findall('s:g',ns) if g.get('class')=='motion')
        end=orbit.findall('s:path',ns)[-1].get('d')
        point=orbit.findall('s:circle',ns)[-1]
        self.assertTrue(end.endswith('767.00 94.00'))
        self.assertEqual((point.get('cx'),point.get('cy')),('767','94'))
        self.assertEqual(orbit.find('s:animateTransform',ns).get('to'),'360 767 281')

    def test_redirect_handler_does_not_follow_moved_repository(self):
        self.assertIsNone(profile.NoRedirect().redirect_request(None,None,None,None,None,'https://not-approved.invalid/x'))
