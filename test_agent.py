"""재현성·라우팅 검증 테스트.

이 프로젝트의 핵심 주장 — "같은 입력이면 항상 같은 결과,
불확실하면 사람 검수" — 를 말이 아니라 테스트로 증명한다.
"""

from agent import build


def invoke(app, query: str, thread_id: str) -> dict:
    return app.invoke({"query": query}, {"configurable": {"thread_id": thread_id}})


def test_reproducibility():
    """같은 질문이면 그래프를 새로 만들어도, thread가 달라도 결과가 같다."""
    q = "축제 후기에서 긍정 비율을 알려줘"
    out1 = invoke(build(), q, "t1")
    out2 = invoke(build(), q, "t2")
    assert out1["plan"] == out2["plan"]
    assert out1["result"] == out2["result"]
    assert out1["answer"] == out2["answer"]


def test_agreement_routes_to_summarize():
    """두 모델이 합의하면 사람 개입 없이 요약 경로로 간다."""
    out = invoke(build(), "축제 후기에서 긍정 비율을 알려줘", "t3")
    assert out["needs_review"] is False
    assert "합의" in out["answer"]


def test_disagreement_routes_to_human_review():
    """판단이 갈리면 답을 지어내지 않고 사람 검수로 보낸다."""
    out = invoke(build(), "이 애매한 후기의 감성을 판정해줘", "t4")
    assert out["needs_review"] is True
    assert "검수 대기" in out["answer"]
