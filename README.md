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

```
START → planner → executor → cross_verify ──(합의)────→ summarize ──→ END
                                  └────────(불일치)──→ human_review → END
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
LLM 호출 없이 mock으로 동작하도록 만들어 구조 자체에 집중했습니다
(planner/cross_verify를 실제 LLM 호출로 교체하면 그대로 확장됩니다).

## 배운 것

- **StateGraph**: 공유 State를 노드들이 갱신하며 흐르는 상태 그래프
- **Conditional Edge**: 상태(불확실성)에 따라 경로를 분기 — 실무의 "갈리면 검수행"과 동일
- **Checkpointer**: thread_id별 상태 저장으로 재현·재개 — 실무의 evidence·rerun과 같은 목적
- 실무에서 직접 구현했던 구조가 프레임워크 개념과 어떻게 대응되는지, 그리고
  어느 지점(결정론 실행 보장, 감사 로그)은 여전히 직접 설계가 필요한지
