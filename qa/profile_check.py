"""Checks that editing a major in 내 정보 renames its field instead of adding a second one.
usage: python qa/profile_check.py"""
import json, pathlib
from playwright.sync_api import sync_playwright

APP = 'file://' + str(pathlib.Path(__file__).resolve().parent.parent / 'MYkrokosmos' / 'MYkrokosmos.html')
STATE = dict(version=1, tutorialDone=True, profile=dict(name='테스터', majors=[]), categories=[], tagCats={}, goal=dict(name='', areas=[]), virtuals=[], experiences=[])

with sync_playwright() as p:
    pg = p.chromium.launch().new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script(f"if(!localStorage.getItem('byeoljari.v1'))localStorage.setItem('byeoljari.v1',{json.dumps(json.dumps(STATE))});")
    pg.goto(APP); pg.wait_for_timeout(800)
    cats = lambda: pg.evaluate("JSON.parse(localStorage.getItem('byeoljari.v1')).categories.map(c=>[c.id,c.name,c.group])")
    def save(m1, m2=''):
        pg.click('[data-go="me"]'); pg.wait_for_selector('#me-m1')
        pg.fill('#me-m1', m1); pg.fill('#me-m2', m2); pg.click('#me-save'); pg.wait_for_timeout(300)
    save('경영학', '통계학'); first = cats()
    assert [c[1] for c in first] == ['경영학', '통계학'], first
    save('디지털경영', '통계학'); after = cats()
    assert [c[1:] for c in after] == [['디지털경영', '디지털경영'], ['통계학', '통계학']], after
    assert after[0][0] == first[0][0], 'renamed field keeps its id, so records stay linked'
    save('디지털경영'); assert [c[1] for c in cats()] == ['디지털경영'], cats()   # removed major's field goes too
    assert not errs, errs
    print('ok: 전공을 고치면 분야가 바뀌고, 지우면 사라져요')
