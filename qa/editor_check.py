"""Checks the editor's two AI helpers with a fake microphone and a scripted fake AI (no key, no network to OpenRouter).
1. 받아쓰기 확인: only marks whose words are really in the dictated text are shown, and only the chosen ones change the body.
2. AI 태그 추천: suggested tags are only chips; a tag is saved only if the viewer picks it.
usage: python qa/editor_check.py"""
import json, pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
APP = 'file://' + str(ROOT / 'MYkrokosmos' / 'MYkrokosmos.html')
STATE = dict(version=1, tutorialDone=True, profile=dict(name='테스터', majors=[]), categories=[], tagCats={}, goal=dict(name='', areas=[]), virtuals=[], experiences=[])
HEARD = '공모전에서 탐정을 맡았고 쿼리를 짰다'
MARKS = {'marks': [
    {'quote': '탐정', 'suggestion': '팀장', 'reason': '공모전에서 맡는 역할이라 팀장 같아요.'},
    {'quote': '짰다', 'suggestion': '짜다', 'reason': '맞춤법이에요.'},
    {'quote': '탐색', 'suggestion': '팀장', 'reason': '글에 없는 단어'},          # not in the dictated text: must be dropped
    {'quote': '공모전', 'suggestion': '공모 전', 'reason': '띄어쓰기'}]}       # spacing only: must be dropped
TAGS = {'tags': ['SQL', '리더십'], 'categories': []}
# a fake microphone in the shape of the `dictation` capability; `sample` is refused so the OpenRouter path (faked below) answers
MIC = """window.claude={use:async n=>{ if(n!=='dictation') throw {code:'unavailable'};
  const hs={p:[],f:[],s:[]}, on=k=>h=>{hs[k].push(h); return ()=>{};};
  return {onPartial:on('p'), onFinal:on('f'), onState:on('s'),
    start:async()=>{ hs.s.forEach(h=>h({state:'listening'})); hs.f.forEach(h=>h({text:HEARD})); hs.s.forEach(h=>h({state:'idle'})); },
    stop:async()=>{}}; }};""".replace('HEARD', json.dumps(HEARD, ensure_ascii=False))

def page(b):
    pg = b.new_page(viewport={'width': 1200, 'height': 1000}, locale='ko-KR'); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    def ai(route):
        prompt = json.loads(route.request.post_data)['messages'][0]['content']
        answer = MARKS if '음성 인식이 받아적은' in prompt else TAGS
        route.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin': '*'},
                      body=json.dumps({'choices': [{'message': {'content': json.dumps(answer, ensure_ascii=False)}}]}))
    pg.route('https://openrouter.ai/**', ai)
    pg.add_init_script(MIC + f"if(!localStorage.getItem('byeoljari.v1'))localStorage.setItem('byeoljari.v1',{json.dumps(json.dumps(STATE))});"
                       "localStorage.setItem('byeoljari.ui.orKey','sk-or-test');")
    pg.goto(APP); pg.wait_for_timeout(800)
    pg.click('[data-new-record]'); pg.wait_for_selector('#ed-title')
    return pg, errs

with sync_playwright() as p:
    b = p.chromium.launch()

    # 1. dictation check
    pg, errs = page(b)
    pg.fill('#ed-title', '공모전'); pg.click('#ed-mic')
    assert pg.input_value('#ed-body') == HEARD, pg.input_value('#ed-body')          # the fake microphone wrote the body
    pg.click('#ed-fix'); pg.wait_for_selector('.wa-mark')
    shown = pg.locator('.wa-mark').all_inner_texts()
    assert len(shown) == 2 and '탐정' in shown[0] and '짰다' in shown[1], shown       # the made-up and spacing-only marks are dropped
    pg.locator('.wa-mark').first.click(); pg.click('text=‘팀장’로 바꾸기')            # choose only 탐정 → 팀장
    pg.click('#ed-fix-ok')
    assert pg.input_value('#ed-body') == '공모전에서 팀장을 맡았고 쿼리를 짰다', pg.input_value('#ed-body')   # 짰다 was not chosen, so it stays
    assert not errs, errs; pg.close()
    print('ok  dictation check shows only marks found in the text, and applies only the chosen ones')

    # 2. AI tag suggestions
    pg, errs = page(b)
    pg.fill('#ed-title', '학회 실습'); pg.fill('#ed-body', '데이터베이스에서 쿼리로 자료를 뽑았다')
    pg.click('#ed-ai'); pg.wait_for_selector('#ed-sugg [data-add="리더십"]')
    assert pg.locator('#ed-sugg [data-add="SQL"]').count() == 1                       # suggested as chips
    assert '아직 고른 태그가 없어요' in pg.inner_text('#ed-tags')                         # but nothing is on the record yet
    pg.click('#ed-sugg [data-add="SQL"]'); pg.click('#ed-save'); pg.wait_for_timeout(300)
    saved = json.loads(pg.evaluate("localStorage.getItem('byeoljari.v1')"))['experiences']
    assert len(saved) == 1 and saved[0]['tags'] == ['SQL'], saved                    # 리더십 was suggested but not picked
    assert not errs, errs; pg.close()
    print('ok  AI-suggested tags are saved only when the viewer picks them')
    b.close()
