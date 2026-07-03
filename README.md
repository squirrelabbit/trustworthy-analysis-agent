# trustworthy-analysis-agent

> "LLM은 계획만, 실행은 결정론, 교차검증 후 불확실하면 사람 검수" —
> 실무에서 직접 설계한 신뢰 가능한 분석 에이전트 구조를 **LangGraph로 재현**한 프로젝트입니다.

## 왜 이 프로젝트인가

실무에서 LLM 기반 분석 실행 플랫폼을 설계하면서, LLM이 도구를 자유롭게 호출하는 agent 방식 대신
**계획 생성(LLM)과 실행(결정론 함수)을 분리**하고, 모델 출력은 **교차검증 + human-in-the-loop**로
통제하는 구조를 직접 구현했습니다. 재현성·감사 가능성·비용 상한이 이유였습니다.

이 저장소는 같은 구조를 LangGraph(StateGraph · Conditional Edge · Checkpointer)로 재현해,
프레임워크가 이 패턴을 어떻게 표현하는지 확인한 학습 프로젝트입니다.

## 그래프 구조

컴파일된 그래프에서 직접 생성한 다이어그램입니다 (`build().get_graph().draw_mermaid()`).

```mermaid
graph TD;
	__start__([__start__]):::first
	planner(planner)
	executor(executor)
	cross_verify(cross_verify)
	human_review(human_review)
	summarize(summarize)
	__end__([__end__]):::last
	__start__ --> planner;
	planner --> executor;
	executor --> cross_verify;
	cross_verify -.합의.-> summarize;
	cross_verify -.불일치.-> human_review;
	human_review --> __end__;
	summarize --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```

## 실무 구조 ↔ LangGraph 개념 매핑

| 실무 플랫폼 | LangGraph | 이 저장소 |
| --- | --- | --- |
| 실행 컨텍스트(질문·계획·결과·라벨) | `State` (TypedDict) | `State` 7개 필드 |
| LLM planner — 계획만 생성, 실행 권한 없음 | Node | `planner` |
| 결정론 executor — 같은 입력 = 같은 결과 | Node | `executor` |
| 모델 교차검증 — 불일치를 불확실성 신호로 | Node | `cross_verify` |
| 불확실 케이스만 사람 검수 (HITL) | Node + **Conditional Edge** | `human_review` + `route` |
| 실행 기록·재현 (evidence, rerun) | **Checkpointer** (`MemorySaver`, thread_id) | `build()` |

## 실행

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python agent.py
```

출력에서 합의 경로(`summarize`)와 불일치 경로(`human_review`)가 모두 도는 것을 확인할 수 있습니다.

```
Q: 축제 후기에서 긍정 비율을 알려줘
  라벨: A=긍정 / B=긍정
  경로: summarize (합의)
  답변: 두 모델 합의 — 긍정 62건 / 부정 38건 (총 100건)

Q: 이 애매한 후기의 감성을 판정해줘
  라벨: A=긍정 / B=부정
  경로: human_review (HITL)
  답변: [검수 대기] 모델 판단 불일치 (A=긍정 / B=부정) — 사람 확인 필요
```

LLM 호출 없이 mock으로 동작하도록 만들어 구조 자체에 집중했습니다
(planner/cross_verify를 실제 LLM 호출로 교체하면 그대로 확장됩니다).

## 테스트 — 주장을 코드로 증명

"같은 입력이면 같은 결과"와 "불확실하면 사람 검수"는 이 구조의 존재 이유라서, 테스트로 고정해 두었습니다.

```bash
pytest -q   # 3 passed
```

- `test_reproducibility` — 그래프를 새로 만들고 thread를 바꿔도 같은 질문은 같은 결과
- `test_agreement_routes_to_summarize` — 합의 시 사람 개입 없이 요약 경로
- `test_disagreement_routes_to_human_review` — 불일치 시 답을 지어내지 않고 검수 경로

## 배운 것

- **StateGraph**: 공유 State를 노드들이 갱신하며 흐르는 상태 그래프
- **Conditional Edge**: 상태(불확실성)에 따라 경로를 분기 — 실무의 "갈리면 검수행"과 동일
- **Checkpointer**: thread_id별 상태 저장으로 재현·재개 — 실무의 evidence·rerun과 같은 목적
- 실무에서 직접 구현했던 구조가 프레임워크 개념과 어떻게 대응되는지, 그리고
  어느 지점(결정론 실행 보장, 감사 로그)은 여전히 직접 설계가 필요한지
