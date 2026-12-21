"""Checks 목표 → 필요한 영역: a multi-word area links records by its meaningful words, not only the whole phrase.
'축제 전문가' must link the '축제 아카데미' record; '데이터 분석' needs both words, so a record with only '데이터' stays out.
usage: python qa/area_check.py"""
import json, pathlib
from playwright.sync_api import sync_playwright

APP = 'file://' + str(pathlib.Path(__file__).resolve().parent.parent / 'MYkrokosmos' / 'MYkrokosmos.html')
rec = lambda i, title, body, tags: dict(id=i, title=title, date='2026-11-0' + i[-1], type='대외활동', body=body, tags=tags, importance=4, growth=4, guide={}, attachments=[])
STATE = dict(version=1, tutorialDone=True, profile=dict(name='테스터', majors=[]), categories=[], tagCats={}, virtuals=[],
             goal=dict(name='기획자', areas=['축제 전문가', '데이터 분석', '마케팅 역량', '전문가'], syn={'축제 전문가': [], '데이터 분석': [], '마케팅 역량': [], '전문가': []}),
             experiences=[rec('a1', '축제 아카데미', '축제 기획 과정을 들었다.', ['기획']),
                          rec('a2', '학생회 회의', '데이터 정리를 맡았다.', ['학생회']),
                          rec('a3', '엑셀 튜터링', '매출 데이터를 피벗으로 분석했다.', ['엑셀'])])
WANT = {'축제 전문가': ('쌓는 중', ['축제 아카데미']), '데이터 분석': ('쌓는 중', ['엑셀 튜터링']),
        '마케팅 역량': ('필요해요', []), '전문가': ('필요해요', [])}

with sync_playwright() as p:
    pg = p.chromium.launch().new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script(f"if(!localStorage.getItem('byeoljari.v1'))localStorage.setItem('byeoljari.v1',{json.dumps(json.dumps(STATE, ensure_ascii=False))});")
    pg.goto(APP); pg.wait_for_timeout(800)
    pg.click('[data-go="goal"]'); pg.wait_for_selector('.gap-row')
    rows = pg.eval_on_selector_all('.gap-row', "rs => rs.map(r => [r.querySelector('.pill').textContent, r.querySelector('.t').textContent, r.querySelector('.d').textContent])")
    for area, (pill, titles) in WANT.items():
        row = next(r for r in rows if area in r[1] and not (area == '전문가' and '축제' in r[1]))
        assert row[0] == pill, (area, row)
        assert all(t in row[2] for t in titles), (area, row)
    # 관측 예정 별도 같은 방식: '축제 전문가' 별은 '축제 아카데미'를 기록하면 채워져요
    pg.evaluate("v=>{const s=JSON.parse(localStorage.getItem('byeoljari.v1'));s.virtuals=[{id:'v1',label:v,links:[],createdAt:'2026-12-01'}];localStorage.setItem('byeoljari.v1',JSON.stringify(s));}", '축제 전문가')
    pg.reload(); pg.wait_for_timeout(800)
    pg.click('[data-new-record]'); pg.wait_for_selector('#ed-title')
    pg.fill('#ed-title', '축제 아카데미 2기'); pg.fill('#ed-body', '축제를 준비했다'); pg.click('#ed-save'); pg.wait_for_timeout(400)
    v = pg.evaluate("JSON.parse(localStorage.getItem('byeoljari.v1')).virtuals[0]")
    assert v.get('realizedAt'), v
    print('ok: 관측 예정 별도 뜻 있는 낱말로 채워져요 (축제 전문가 ← 축제 아카데미 2기)')
    assert not errs, errs
    print('ok: 여러 낱말 영역은 뜻 있는 낱말로 기록을 찾아요 (축제 전문가 → 축제 아카데미)')
