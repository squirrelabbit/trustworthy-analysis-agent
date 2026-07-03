"""
trustworthy-analysis-agent

실무 플랫폼의 핵심 구조 — "LLM은 계획만, 실행은 결정론, 교차검증 후
불확실하면 사람 검수" — 를 LangGraph로 재현한 학습용 에이전트.

노드 본체(TODO)를 직접 채우는 것이 이 프로젝트의 목적.
완성 기준: `python agent.py` 실행 시 합의/불일치 두 경로가 모두 출력된다.
"""

from typing import TypedDict, Literal

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver


class State(TypedDict):
    query: str          # 사용자 질문
    plan: list          # planner가 생성한 실행 계획 (LLM 역할)
    result: dict        # executor의 결정론적 실행 결과
    label_a: str        # 모델 A의 라벨
    label_b: str        # 모델 B의 라벨
    needs_review: bool  # 두 라벨 불일치 → 사람 검수 필요
    answer: str         # 최종 답변


# ── 노드: 각 함수는 갱신할 state 일부만 dict로 반환하면 LangGraph가 병합한다 ──


def planner(state: State) -> dict:
    """LLM 역할: 질문을 보고 '계획만' 생성한다 (실행 권한 없음).

    TODO: state["query"]를 참고해 plan 리스트를 만들어 반환.
    mock 예시: return {"plan": ["filter", "aggregate", "summarize"]}
    """
    return {"plan": ["filter", "aggregate", "summarize"]}

def executor(state: State) -> dict:
    """결정론 실행: 같은 plan + 같은 입력 = 항상 같은 결과.

    TODO: state["plan"]을 순회하며 mock 계산 결과를 만들어
    {"result": {...}} 형태로 반환. (랜덤 금지 — 결정론이 포인트)
    """
    # 같은 plan이면 항상 같은 결과 (mock — 실무에선 DuckDB 집계가 이 자리)
    return {"result": {"positive": 62, "negative": 38, "total": 100}}


def cross_verify(state: State) -> dict:
    """교차검증: 서로 다른 두 모델이 result에 라벨을 붙인다고 가정.

    TODO: label_a, label_b를 mock으로 생성하되, query 내용에 따라
    합의/불일치가 갈리게 만들 것 (예: "애매"가 들어가면 불일치).
    반환 예: {"label_a": ..., "label_b": ..., "needs_review": label_a != label_b}
    """
    q = state["query"]
    if "애매" in q:                      # mock: 애매한 질문이면 두 모델의 판단이 갈린다
        label_a, label_b = "긍정", "부정"
    else:
        label_a, label_b = "긍정", "긍정"
    return {"label_a": label_a, "label_b": label_b, "needs_review": label_a != label_b}


def human_review(state: State) -> dict:
    """HITL: 불확실 케이스만 사람 검수로 보낸다.

    TODO: {"answer": "[검수 대기] ..."} 형태로 반환.
    """
    return {"answer": f"[검수 대기] 모델 판단 불일치 (A={state['label_a']} / B={state['label_b']}) — 사람 확인 필요"}

def summarize(state: State) -> dict:
    """합의 케이스: 결과를 요약해 최종 답변으로.

    TODO: {"answer": ...} 반환.
    """
    r = state["result"]
    return {"answer": f"두 모델 합의 — 긍정 {r['positive']}건 / 부정 {r['negative']}건 (총 {r['total']}건)"}

def route(state: State) -> Literal["human_review", "summarize"]:
    """Conditional Edge: 상태를 보고 다음 노드를 고른다."""
    return "human_review" if state["needs_review"] else "summarize"


def build():
    g = StateGraph(State)
    # TODO 1: 노드 5개 등록 — g.add_node("planner", planner) ...
    # TODO 2: 고정 엣지 — START → planner → executor → cross_verify
    # TODO 3: 조건부 엣지 —
    #   g.add_conditional_edges("cross_verify", route,
    #       {"human_review": "human_review", "summarize": "summarize"})
    # TODO 4: 종료 엣지 — human_review → END, summarize → END
    g.add_node("planner",planner)
    g.add_node("executor",executor)
    g.add_node("cross_verify",cross_verify)
    g.add_node("human_review",human_review)
    g.add_node("summarize",summarize)
    
    g.add_edge(START, "planner")
    g.add_edge("planner", "executor")
    g.add_edge("executor", "cross_verify")

    g.add_conditional_edges("cross_verify", route,
        {"human_review": "human_review", "summarize": "summarize"})
    g.add_edge("human_review", END)
    g.add_edge("summarize", END)

    return g.compile(checkpointer=MemorySaver())


if __name__ == "__main__":
    app = build()

    queries = [
        "축제 후기에서 긍정 비율을 알려줘",  # 목표: 두 모델 합의 → summarize 경로
        "이 애매한 후기의 감성을 판정해줘",  # 목표: 두 모델 불일치 → human_review 경로
    ]

    for i, q in enumerate(queries):
        # Checkpointer: thread_id별로 상태가 저장돼 재현·재개가 가능하다
        config = {"configurable": {"thread_id": f"demo-{i}"}}
        out = app.invoke({"query": q}, config)
        path = "human_review (HITL)" if out["needs_review"] else "summarize (합의)"
        print(f"\nQ: {q}")
        print(f"  plan: {out['plan']}")
        print(f"  라벨: A={out['label_a']} / B={out['label_b']}")
        print(f"  경로: {path}")
        print(f"  답변: {out['answer']}")
