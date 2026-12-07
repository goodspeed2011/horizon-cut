# Korea: 어디에나 달이 뜬다

**어디에나 달이 뜬다**

약 20초 길이의 영상이다. 모든 숏에서 한국의 둥근 것 하나가 달처럼 화면 아래에서 떠오른다. 백자 달항아리, 경주의 왕릉,
실리콘 웨이퍼, 라면 한 냄비, 갓, 로켓 아래의 연기. 컷은 모두 하드 컷이고, 곡선은 움직이지 않으며, 바뀌는 것은 대상뿐이다.
옛것과 새것이 번갈아 나온다. 마지막에는 달이 뒤로 물러나 ‘한국’이라는 글자에서 ㅎ의 동그라미가 된다.

언어: [English](README.md) · 한국어 (이 파일) · [中文](README.zh.md)

![버전 2의 숏을 순서대로 늘어놓은 것](docs/contact-sheet-v2.jpg)

## 아이디어의 출처

이 영상의 편집 방식은 Anthropic의 Claude Opus 5.5 발표 영상을 따른다. 하드 컷만 쓰고, 모든 숏에서 호 하나의 꼭대기가
화면의 같은 높이에 놓인다. 우리는 그 영상을 측정해서 편집에 쓰인 수치를 얻었다(`docs/rules.md`). 그 영상의 화면, 소리, 글은
여기에 쓰지 않았고, 이 프로젝트는 Anthropic과 아무 관련이 없다.

우리가 만든 것은 주제, 달, 그림, 글, 워드마크, 그리고 이 저장소의 모든 코드이다.
호의 모양도 바꾸었다. 참조한 영상에서 호는 화면 전체를 가로지르는 지평선이다. 우리의 첫 그림들은 그렇게 구도를 잡았는데,
무엇을 담은 그림인지 아무도 알아보지 못했다. 여기서 호는 화면 가운데에 서 있는 둥근 것의 윗반쪽이며, 그래서 그 대상을
알아볼 수 있다.

## 만드는 과정

| 단계 | 하는 일 | 사용한 것 |
|---|---|---|
| 1. 참조 영상 측정 | 컷의 위치, 호의 위치, 각 숏의 길이 | PostLumina(`scenes` 분석, QC), `tools/cuts.py`, `tools/arc.py`, `tools/measure_film.py` |
| 2. 대상 고르기 | 본래 둥근 한국의 사물 목록. 각각 실물이 어떻게 생겼는지 대조해 확인한다 | `prompts/candidates-v3.json` |
| 3. 프롬프트 쓰기 | 구도, 질감, 글자를 넣지 않는다는 규칙은 한 가지 문구로 통일하고, 목록에는 그것이 무엇인지만 적는다 | `tools/prompt_sheet.py` → `prompts/candidates-v3.md` |
| 4. 그림 만들기 | 대상마다 정지 이미지 한 장 | OpenAI의 이미지 모델, Codex에 내장된 이미지 도구를 통해 |
| 5. 호 고정 | 각 정지 이미지에서 호를 찾아, 호의 꼭대기가 화면 한가운데 절반 높이에 오는 크롭을 계산한다. 확대·축소와 이동만 한다. 호가 단색 배경 위쪽에 높이 놓인 경우에는 배경을 위로 이어 붙인다 | `tools/arc.py`, `tools/lock.py`, `tools/lock_recipe.py`, `tools/backdrop.py` |
| 6. 컷 편집 | 숏과 그 길이(프레임 단위)를 적은 편집 목록 | `edits/cut-v*.json` |
| 7. 조립 | 정지 이미지를 자르고, 정확한 길이의 클립으로 만들고, 하드 컷으로 잇는다 | PostLumina |
| 8. 코드로 만든 숏 | 글자가 있는 숏과 마지막 워드마크는 코드로 그린다 | `tools/render_cut.py`, `tools/wordmark.py` |
| 9. 검사 | 컷이 맞는 프레임에 있는지, 호가 기준선에 있는지, 깜빡임이 없는지, 프레임이 빠지거나 반복되지 않는지. 모든 숏의 프레임을 한 장에 모은 그림도 만든다 | `tools/measure_film.py`, PostLumina QC, `tools/contact_sheet.py` |

명령어는 `docs/REPLICATE.md`에 있다. `docs/worklog.md`는 작업 일지로, 모든 단계와 그 비용, 실행한 PostLumina 작업,
확인된 사항을 잘못된 것까지 포함해 적었다.

## 저장소의 구성

```
tools/     the gauges, the lock, the prompt composer, the renderer, the cost guard
tests/     tests for all of the above (pytest)
prompts/   the subject lists and the prompts made from them, every version
edits/     edit lists, lock recipes and hand-set lock points
docs/      the rules of the cut, how to replicate, the work log, a contact sheet of the film
costs/     every paid generation call, one line each
```

그림, 클립, 렌더 결과물은 저장소에 없다(`.gitignore` 참조). 위의 파일들로 만들 수 있다.

## 필요한 것

- Python 3.11 이상과 `numpy`, `pillow`(`pyproject.toml`). 테스트에는 `pytest`.
- 경로에 있는 `ffmpeg`와 `ffprobe`.
- 미디어 작업에는 PostLumina. 파일 복사, 자르기, 클립 만들기, 잇기, QC에 쓴다. PostLumina가 없으면
  `tools/render_cut.py`가 정지 이미지와 고정 레시피만으로 영상 전체를 렌더할 수 있다.
- 그림을 만들 이미지 모델. `prompts/`의 프롬프트로 어떤 모델이든 쓸 수 있다.
- 처음 세 단어를 위한 한국어 글꼴(우리는 Nanum Myeongjo를 썼다). 마지막 워드마크에는 글꼴이 필요 없다.
  선과 원으로 그린다.

```
python -m venv .venv && .venv/bin/pip install numpy pillow pytest
.venv/bin/python -m pytest -q
```

## 모델과 비용

| 대상 | 모델 | 비용 |
|---|---|---|
| 영상에 쓴 그림 | OpenAI의 이미지 모델, Codex에 내장된 이미지 도구를 통해. 이 도구는 모델의 버전을 알려 주지 않는다 | 구독에 포함 |
| 첫 번째 목록에서 만든 비교용 그림 열두 장(영상에는 쓰지 않음) | fal의 Seedream 5.5 | $0.36 |
| 대상 조사, 프롬프트, 코드, 편집 | Claude (Claude Code) | 계산하지 않음 |

유료 호출은 모두 `tools/fal_client.py`를 거친다. 이 도구는 먼저 가격을 조회하고, 배치당 상한을 넘으면 거부하며,
`costs/cost_log.jsonl`에 한 줄을 기록한다.

영상의 모든 그림은 AI가 생성했다. 실존 인물이 나오는 그림은 없고, 생성된 글자가 들어간 그림도 없다.
화면의 모든 글자는 코드로 그렸다.

## 현황

버전 2가 조립되어 있다. 35개의 숏과 마지막 워드마크, 494프레임, 19.8초이다
(`edits/cut-v2.json`). 정지 이미지로 이루어져 있고 소리가 없다.

아직 남은 것:

- 움직임. 버전 2에서 김, 불, 연기는 멈춰 있다(`docs/rules.md`의 규칙 6).
- 소리.
- 달. 첫 숏의 보름달과 마지막 시퀀스의 온전한 달은 생성한 그림이라 표면이 실제 달과 다르다. 사진으로 바꿀 예정이다.
- 만들어 놓고 영상에서 뺀 대상이 아홉 개 있다. 어떤 것이고 왜 뺐는지는 `docs/worklog.md`에 있다.
