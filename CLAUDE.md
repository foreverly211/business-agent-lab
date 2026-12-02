# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project status

The project is **MYkrokosmos** (formerly 너의 별자리는?), a Korean-language experience-graph web app prototype for university students (see README.md for the feature list).

- `MYkrokosmos/MYkrokosmos.html` is the whole app: one self-contained HTML file with inline CSS and vanilla JS. The only external dependencies are d3 7.8.5 (cdnjs) and the Noto Sans KR Google Font.
- There is no build step or package manifest. `qa/qa.py` is a Playwright browser QA script (uses `qa/sample_state.json`). To run it, open `MYkrokosmos/MYkrokosmos.html` in a browser.
- The same page is also published as a claude.ai Artifact. When publishing it there, strip the leading `<!doctype html>…<body>` wrapper and the trailing `</body></html>`, because the Artifact tool adds its own skeleton.
- State lives in `localStorage` under the key `byeoljari.v1`. The tutorial runs on in-memory sample data (`makeSample`) and never persists it.
- In the editor, `✦ AI로 분류하기` asks AI (`askAI`) for tags and major fields. It uses the viewer's OpenRouter key first (내 정보 → AI 연결, saved in localStorage as `byeoljari.ui.orKey`/`orModel`, default model `openrouter/free`, never committed), and otherwise Claude through the artifact `sample` capability, and the mic button appends speech to the body (`dictation` capability, or the browser's own SpeechRecognition via `webSpeech()` outside claude.ai, which restarts through pauses). After dictation stops, `✦ AI로 받아쓰기 확인` works like the Writing Analyzer demo: `askAI` returns marks (exact quote → suggestion → reason) for words it thinks were misheard, `checkMarks` keeps only quotes found in the dictated text, not overlapping and not spacing/punctuation-only, and the viewer accepts each change before `고른 것 적용`. AI never rewrites the text. Both are hidden when the capability is unavailable, for example outside claude.ai. The keyword dictionary (`DICT`, `DOMAIN_HINTS`) is still the fallback for tag suggestions. Writing-guide questions (`ASPECTS`/`TAG_Q`) and the analysis comment (`analysisText`) are still rule-based. Publish with capabilities `{downloads, sample, dictation}`.
- 목표 → 공고와 비교하기 (`runGoalCheck`) is the app's agent. `askAI` extracts requirements from a pasted posting (`checkRequirements` drops quotes not in the posting), then `askAgent` runs a tool loop in which the model calls `search_experiences` over the records. `findEvidence` accepts only records a search returned, and sends requirements with no evidence after one search back to the agent; 필요해요 needs two different searches, otherwise 확인 못 했어요. The result is saved in `state.goal.check`. Run `python qa/goal_check.py` after changing it (scripted fake AI, no key needed).
- The graph follows 조합 시안 A from the design canvas: a photo-like ground painted once on `#graph-bg` (`paintSkyGround`), experience stars drawn as halo stars coloured by activity type (`STARLIGHT`/`TYPE_LIGHT`) with no labels on the sky (hover tooltip `showTip`, click opens the panel placed next to the star by `placePanel`), and experiences clustered by activity type inside dashed zones. Majors are not drawn on the sky. Virtual stars are called 관측 예정 별 and drawn as faint stars. On first open `openWelcome` asks for a required name before the tutorial.
- UI copy is Korean, in a polite 해요체 tone. The visual direction is based on Apple's website.

Adjusting File

dummy line
