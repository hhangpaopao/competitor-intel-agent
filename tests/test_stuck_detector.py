"""StuckDetector 空转检测的回归测试（pytest）。

对应真实故障样本：单轮 378 次换问法调用助手工具（232 种参数），
旧检测器只按"同工具+同参数"判重，因此这些调用一次都没告警。
本文件固化现行设计的不变量：
1. 同工具 + 同参数在 12 步滑窗内 >=4 次 -> 告警；
2. 同一签名告警后有 5 次冷却，避免刷屏；
3. 同工具但参数不同（换问法）不告警 —— 那是正常探索，交给 8 次提问熔断；
4. 会话隔离、每轮 reset 清空窗口与告警计数；
5. 告警累计到 3 次才允许注入一次收尾指令（单一签名因窗口 12 + 冷却 5 最多告警 2 次，需多个不同签名累计）。

运行：uv run pytest tests/test_stuck_detector.py -q
"""
import pytest

from api.monitor import StuckDetector


@pytest.fixture
def detector():
    return StuckDetector()


def _same(d, sid="s1", tool="search_knowledge_base", n=10, args=None):
    """连续 n 次完全相同的工具调用，返回每次的告警文案（None 表示未告警）。"""
    args = {"query": "保温杯竞品有哪些"} if args is None else args
    return [d.observe(sid, tool, args) for _ in range(n)]


def test_same_args_alert_at_fourth_then_cooldown(detector):
    alerts = _same(detector, n=10)
    hit = [i + 1 for i, a in enumerate(alerts) if a]
    assert hit == [4, 9], f"第 4 次应告警、冷却 5 次后第 9 次再告警，实际：{hit}"
    assert "相同参数调用 4 次" in alerts[3]
    assert "相同参数调用 9 次" in alerts[8]
    assert detector.get_alert_count("s1") == 2


def test_different_questions_do_not_alert(detector):
    """回归 378 次换问法场景：同工具不同参数属于正常探索，检测器不误报。"""
    alerts = [
        detector.observe("s1", "create_ask_delete", {"question": f"第{i}种问法"})
        for i in range(40)
    ]
    assert not any(alerts)
    assert detector.get_alert_count("s1") == 0


def test_sessions_are_isolated(detector):
    for _ in range(3):
        assert detector.observe("s1", "t", {"q": "x"}) is None
        assert detector.observe("s2", "t", {"q": "x"}) is None
    assert detector.observe("s1", "t", {"q": "x"}) is not None
    assert detector.get_alert_count("s1") == 1
    assert detector.get_alert_count("s2") == 0


def test_reset_clears_window_and_alert_count(detector):
    _same(detector, n=4)
    assert detector.get_alert_count("s1") == 1
    detector.reset("s1")
    assert detector.get_alert_count("s1") == 0
    assert detector.mark_nudged("s1") is True  # reset 清除"已注入"标记，新一轮允许再次注入
    alerts = _same(detector, n=3)
    assert not any(alerts), "reset 后窗口应清空，不能带着旧计数告警"


def test_sliding_window_drops_old_duplicates(detector):
    _same(detector, n=4)
    for i in range(StuckDetector.WINDOW):
        detector.observe("s1", "t", {"q": f"其他问法{i}"})
    assert detector.observe("s1", "t", {"query": "保温杯竞品有哪些"}) is None


def test_single_signature_cannot_reach_alert_limit(detector):
    """固化现行参数下的真实边界：窗口 12 + 冷却 5 => 单一签名最多告警 2 次。

    第 4 次首次告警、第 9 次再告警；第 14 次时窗口只剩 12 条，
    count - prev = 3 < 冷却 5，再也不会告警。因此收尾指令的累计阈值
    只能由"多个不同签名各自告警"凑够，不能靠单一签名刷出来。
    """
    alerts = _same(detector, n=30)
    assert [i + 1 for i, a in enumerate(alerts) if a] == [4, 9]
    assert detector.get_alert_count("s1") == 2


def test_alert_limit_nudge_only_once(detector):
    for q in ("问法A", "问法B", "问法C"):
        _same(detector, n=4, args={"query": q})
    assert detector.get_alert_count("s1") == StuckDetector.ALERT_LIMIT == 3
    assert detector.mark_nudged("s1") is True
    assert detector.mark_nudged("s1") is False  # 同一轮只注入一次收尾指令
