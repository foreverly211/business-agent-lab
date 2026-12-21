"""Checks 목표 → 공고와 비교하기 with a scripted fake AI (no key, no network to OpenRouter).
usage: python qa/goal_check.py [screenshot.png]"""
import json, pathlib, sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
APP = 'file://' + str(ROOT / 'MYkrokosmos' / 'MYkrokosmos.html')
def exp(id, title, tags, body):
    return dict(id=id, date='2026-05-01', type='프로젝트', title=title, importance=4, growth=4, tags=tags, body=body, guide={}, attachments=[], catAdd=[], catRemove=[], createdAt='2026-05-01')
STATE = dict(version=1, tutorialDone=True, profile=dict(name='테스터', majors=[]), categories=[], tagCats={}, goal=dict(name='분석가', areas=[]), virtuals=[],
    experiences=[exp('e1', '물류 공모전', ['시각화', '물류'], '배송 병목을 대시보드로 보여 줬다.'), exp('e2', '학회 실습', ['Python'], '데이터베이스에서 쿼리로 자료를 뽑았다.'), exp('e3', '밴드 공연', ['도전'], '베이스를 쳤다.')])
POSTING = '[자격요건]\n- SQL 활용이 가능하신 분\n- 데이터 시각화 경험\n[우대사항]\n- AWS 등 클라우드 경험이 있으신 분'
REQS = {'requirements': [
    {'name': 'SQL', 'quote': 'SQL 활용이 가능하신 분', 'kind': 'must'},
    {'name': '데이터 시각화', 'quote': '데이터 시각화 경험', 'kind': 'must'},
    {'name': '클라우드', 'quote': 'AWS 등 클라우드 경험', 'kind': 'nice'},
    {'name': '영어 회화', 'quote': '영어로 회의가 가능한 분', 'kind': 'must'}]}   # not in the posting
def search(*qs): return {'tool': [{'requirement': i, 'query': q} for i, q in qs]}
def res(i, st, ids, why='이유예요.'): return {'requirement': i, 'status': st, 'experiences': ids, 'reason': why}
TAGS = {'list_tags': True}
GOOD = [REQS, TAGS, search((0, 'SQL'), (1, '시각화'), (2, '클라우드')),
    # gives up on 0 and 2 after one search, and cites an id the search never returned
    {'results': [res(0, 'need', []), res(1, 'ok', ['e1', 'made-up', 'e3'], '<img src=x onerror=window.pwned=1>'), res(2, 'need', [])]},
    search((0, '데이터베이스 쿼리'), (2, 'AWS')),
    {'results': [res(0, 'grow', ['e2']), res(2, 'need', [])]},
    # next experiences: one grounded in e2, one citing a record the agent never found, one for a requirement that is already 충분
    {'ideas': [{'requirement': 0, 'idea': '학회 데이터로 SQL 쿼리 짜 보기', 'from': 'e2', 'why': '이미 다룬 데이터라 시작하기 쉬워요.'},
               {'requirement': 2, 'idea': 'AWS 프리티어로 대시보드 배포', 'from': 'e3', 'why': '클라우드를 직접 써 봐요.'},
               {'requirement': 1, 'idea': '시각화 더 하기', 'from': '', 'why': ''}]}]
CLAUDE = """window.claude={use:async n=>{ if(n!=='sample') return null;
  const f=async()=>({text:''});
  f.json=async(p,o)=>{ if(!o.tools) return REQS;
    const out=await o.tools[0].execute({searches:[0,1,2].flatMap(i=>[{requirement:i,query:'대시보드'},{requirement:i,query:'쿼리'}])});
    window.toolOut=out; return {results:[{requirement:0,status:'grow',experiences:['e2'],reason:'r'},{requirement:1,status:'ok',experiences:['e1'],reason:'r'},{requirement:2,status:'need',experiences:[],reason:'r'}]}; };
  return f; }};"""

def run(b, script, key=True, status=200, init='', after=None):
    """Opens the goal view, pastes the posting, presses the button; returns (page, requests, page errors)."""
    pg = b.new_page(viewport={'width': 1200, 'height': 1000}, locale='ko-KR'); sent, errs, left, syn = [], [], list(script), []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    def handle(route):
        body = json.loads(route.request.post_data); cors = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*'}
        if '같은 뜻의 말' in body['messages'][0]['content']:   # adding a goal area asks for same-meaning words; not part of the posting check
            syn.append(body); return route.fulfill(status=200, content_type='application/json', headers=cors, body=json.dumps({'choices': [{'message': {'role': 'assistant', 'content': '{"words":["회귀분석","t검정"]}'}}]}))
        sent.append(body)
        if status != 200: return route.fulfill(status=status, body='{}', headers=cors)
        a = left.pop(0)
        call = ('list_tags', {}) if 'list_tags' in a else ('search_experiences', {'searches': a['tool']}) if 'tool' in a else None
        msg = {'role': 'assistant', 'content': None, 'tool_calls': [{'id': f'c{len(sent)}', 'type': 'function', 'function': {'name': call[0], 'arguments': json.dumps(call[1])}}]} if call else {'role': 'assistant', 'content': json.dumps(a, ensure_ascii=False)}
        route.fulfill(status=200, content_type='application/json', headers=cors, body=json.dumps({'choices': [{'message': msg}]}))
    pg.route('https://openrouter.ai/**', handle)
    pg.add_init_script(init + f"if(!localStorage.getItem('byeoljari.v1'))localStorage.setItem('byeoljari.v1',{json.dumps(json.dumps(STATE))});" + ("localStorage.setItem('byeoljari.ui.orKey','sk-or-test');localStorage.setItem('byeoljari.ui.orModel','openrouter/free');" if key else ''))
    pg.goto(APP); pg.wait_for_timeout(800)
    pg.click('[data-go=goal]'); pg.fill('#gc-text', POSTING)
    pg.fill('#goal-area-in', '통계'); pg.click('#goal-area-add')          # re-renders the view
    assert pg.input_value('#gc-text') == POSTING, 'draft lost on re-render'
    pg.click('#gc-run')
    if after: after(pg)
    pg.wait_for_function("!document.querySelector('#gc-run')?.disabled", timeout=8000); pg.wait_for_timeout(200)
    return pg, sent, errs

def rows(pg): return [r.split('\n') for r in pg.locator('#goal-check .gap-row').all_inner_texts()]

with sync_playwright() as p:
    b = p.chromium.launch()
    pg, sent, errs = run(b, GOOD)
    r = rows(pg); st = {x[1].split(' ')[0]: x[0] for x in r}
    assert len(r) == 3 and '영어 회화' not in str(r), r                     # quote not in the posting is dropped
    assert st == {'SQL': '쌓는 중', '데이터': '충분해요', '클라우드': '필요해요'}, st
    assert '학회 실습' in str(r[0]) and '물류 공모전' in str(r[1]) and '밴드' not in str(r), r
    assert len(sent) == 7 and '다음에 해 볼' in sent[6]['messages'][0]['content'] and sent[3]['messages'][-1]['role'] == 'tool', 'tool result was not returned to the model'
    assert [t['function']['name'] for t in sent[1]['tools']] == ['search_experiences', 'list_tags']
    # 모델 칸이 비어 있으면 에이전트 호출은 Nemotron 3 Ultra부터, 한 번에 끝나는 호출(요구 역량 뽑기, 제안)은 더 빠른 모델부터
    assert all(x['models'][0].startswith('nvidia/nemotron-3-ultra') for x in sent if 'tools' in x), [x.get('models') for x in sent]
    assert all(x['models'][0].startswith('nvidia/nemotron-3.5-super') for x in sent if 'tools' not in x), [x.get('models') for x in sent]
    print('ok  the agent uses the accurate model, one-shot calls use the faster one')
    tags = json.loads(sent[2]['messages'][-1]['content'])['tags']                  # list_tags: names and counts only, no record text
    assert {'name': '시각화', 'count': 1} in tags and '배송' not in sent[2]['messages'][-1]['content'], tags
    assert '태그 목록을 봤어요' in pg.text_content('#goal-check details')
    assert 'SQL' in sent[4]['messages'][0]['content'] and '이미 쓴 검색어' in sent[4]['messages'][0]['content']
    assert '밴드' not in json.dumps(sent, ensure_ascii=False), 'a record no search found was sent to the AI'
    assert not pg.evaluate('window.pwned') and not errs, errs
    if len(sys.argv) > 1: pg.locator('#goal-check details').evaluate('d => d.open = true'); pg.locator('#goal-check').screenshot(path=sys.argv[1])
    pg.locator('[data-gc-virt="클라우드"]').click()
    assert '관측 예정 별 있음' in str(rows(pg)[2])
    pg.reload(); pg.wait_for_timeout(800); pg.click('[data-go=goal]'); assert len(rows(pg)) == 3, 'result not saved'
    pg.locator('#goal-check [data-open-exp]').first.click(); assert pg.locator('.sheet .detail').count(); pg.close()
    print('ok  search, forced second search, checked evidence, save, reload')

    pg, sent, errs = run(b, [REQS] + [{'results': [res(i, 'ok', ['e1']) for i in range(3)]}] * 2)
    assert not rows(pg) and '검색하지 못했어요' in pg.inner_text('#toasts') and not errs; pg.close()
    print('ok  a model that never searches gives no verdict')

    pg, sent, errs = run(b, [], status=429)
    assert 'AI 요청이 많아요' in pg.inner_text('#toasts') and pg.input_value('#gc-text') == POSTING and not errs; pg.close()
    print('ok  rate limit keeps the pasted posting')

    pg, sent, errs = run(b, [], key=False, init=CLAUDE.replace('REQS', json.dumps(REQS, ensure_ascii=False)))
    assert [x[0] for x in rows(pg)] == ['쌓는 중', '충분해요', '필요해요'] and not sent and not errs, rows(pg); pg.close()
    print('ok  Claude path uses the same tool')

    pg, sent, errs = run(b, GOOD)
    t = pg.inner_text('#goal-check')
    assert '학회 데이터로 SQL 쿼리 짜 보기' in t and '학회 실습에서 이어서' in t, t          # grounded in a record the search returned
    assert 'AWS 프리티어로 대시보드 배포' in t and '밴드 공연에서 이어서' not in t            # e3 was never returned for 클라우드
    assert '시각화 더 하기' not in t and not errs                                          # no ideas for a 충분 requirement
    pg.click('#goal-check [data-gc-virt="학회 데이터로 SQL 쿼리 짜 보기"]')
    assert any(v['label'] == '학회 데이터로 SQL 쿼리 짜 보기' for v in json.loads(pg.evaluate("localStorage.getItem('byeoljari.v1')"))['virtuals']); pg.close()
    print('ok  next experiences cite only records the agent found')

    # the viewer checks which found records really count; the verdict follows the checks and survives a reload
    pg, sent, errs = run(b, GOOD)
    pill = lambda name: next(x[0] for x in rows(pg) if x[1].startswith(name))
    assert '‘데이터베이스 쿼리’로 찾음' in pg.inner_text('#goal-check'), pg.inner_text('#goal-check')
    pg.click('[data-pick-req="0"][data-pick-exp="e2"]'); assert pill('SQL') == '필요해요' and '내가 확인함' in str(rows(pg)[0])
    pg.click('[data-pick-req="0"][data-pick-exp="e2"]'); assert pill('SQL') == '쌓는 중'
    pg.click('[data-pick-req="1"][data-pick-exp="e1"]'); assert pill('데이터') == '필요해요'
    pg.reload(); pg.wait_for_timeout(800); pg.click('[data-go=goal]'); assert pill('데이터') == '필요해요' and pill('SQL') == '쌓는 중' and not errs; pg.close()
    print('ok  the viewer confirms which found records count')

    # the search result carries the text around the searched word, not the start of a long record
    long = dict(STATE, experiences=STATE['experiences'] + [exp('e9', '긴 일기', [], '가' * 400 + ' 마지막에 쿼리로 데이터를 뽑아 봤다. ' + '나' * 200)])
    pg, sent, errs = run(b, [REQS, search((0, '쿼리')), {'results': [res(0, 'grow', ['e9'])]}, {'results': []}, {'ideas': []}],
        init=f"localStorage.setItem('byeoljari.v1',{json.dumps(json.dumps(long, ensure_ascii=False))});")
    out = next(m['content'] for m in sent[2]['messages'] if m['role'] == 'tool')
    assert '쿼리로 데이터를' in out and '가' * 60 not in out and '나' * 120 not in out and not errs, out
    pg.close()
    print('ok  search results send the text around the word')

    # goal areas: AI drafts same-meaning words once, the viewer edits them, matching stays word-based
    pg, sent, errs = run(b, GOOD)
    area = lambda name: next(t for t in pg.locator('#goal-results .gap-row').all_inner_texts() if name in t)
    assert '회귀분석' in area('통계') and 't검정' in area('통계'), area('통계')
    pg.fill('#goal-area-in', 'DB'); pg.click('#goal-area-add'); pg.wait_for_timeout(300)
    assert '학회 실습' not in area('DB')                                     # neither 'DB' nor the AI words are in any record
    pg.fill('[data-syn-add="DB"]', '쿼리'); pg.press('[data-syn-add="DB"]', 'Enter')
    assert '학회 실습' in area('DB'), area('DB')                              # found through the body text '쿼리로'
    pg.click('[data-syn-rm="쿼리"][data-syn-area="DB"]')
    assert '학회 실습' not in area('DB') and not errs; pg.close()
    pg = b.new_page(); pg.add_init_script(f"localStorage.setItem('byeoljari.v1',{json.dumps(json.dumps(STATE))});"); pg.goto(APP); pg.wait_for_timeout(800)
    pg.click('[data-go=goal]'); pg.fill('#goal-area-in', 'MySQL'); pg.click('#goal-area-add')
    assert '학회 실습' in pg.inner_text('#goal-results'); pg.close()            # no AI: the keyword dictionary links MySQL to 쿼리
    print('ok  goal areas match same-meaning words')

    # summary: the AI comment keeps only sentences that cite real records
    pg = b.new_page(viewport={'width': 1200, 'height': 1000}, locale='ko-KR'); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); asked = []
    def summ(route):
        asked.append(json.loads(route.request.post_data)['messages'][0]['content'])
        out = {'sentences': [{'text': '물류(e1)와 시각화(e1, e2)가 id: e2 이어져요.', 'exps': ['e1']}, {'text': '지어낸 문장이에요.', 'exps': ['made-up']},
                             {'text': '<img src=x onerror=window.pwned=1>', 'exps': ['e2']}, {'text': '근거 없는 문장', 'exps': []}]}
        route.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin': '*'}, body=json.dumps({'choices': [{'message': {'content': json.dumps(out, ensure_ascii=False)}}]}))
    pg.route('https://openrouter.ai/**', summ)
    pg.add_init_script(f"if(!localStorage.getItem('byeoljari.v1'))localStorage.setItem('byeoljari.v1',{json.dumps(json.dumps(STATE))});localStorage.setItem('byeoljari.ui.orKey','sk-or-test');")
    pg.goto(APP); pg.wait_for_timeout(800); pg.click('[data-go=summary]'); pg.click('#an-run'); pg.wait_for_selector('#an-run:not([disabled])')
    t = pg.inner_text('#analysis-card')
    assert '물류와 시각화가 이어져요.' in t and '물류 공모전' in t and '지어낸 문장' not in t and '근거 없는 문장' not in t, t
    assert not pg.evaluate('window.pwned') and not errs and '배송 병목' in asked[0], errs
    pg.reload(); pg.wait_for_timeout(800); pg.click('[data-go=summary]'); assert 'AI 분석' in pg.inner_text('#analysis-card') and len(asked) == 1, 'comment not saved'
    pg.close()
    print('ok  summary comment keeps only sentences citing real records')
    b.close()
