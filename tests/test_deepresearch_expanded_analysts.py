from tradingagents.agents.quality_gate import ANALYST_NAMES, REPORT_FIELDS, _build_review_prompt
from tradingagents.graph.propagation import Propagator
from tradingagents.graph.setup import GraphSetup


class DummyWorkflow:
    def __init__(self):
        self.nodes = set()

    def add_node(self, name, node):
        self.nodes.add(name)

    def add_edge(self, *_args, **_kwargs):
        pass

    def add_conditional_edges(self, *_args, **_kwargs):
        pass


class DummyConditionalLogic:
    def __getattr__(self, name):
        if name.startswith("should_continue_"):
            return lambda _state: ""
        raise AttributeError(name)


def test_initial_state_includes_expanded_reports():
    state = Propagator().create_initial_state("600519", "2026-06-28")
    assert state["institution_report"] == ""
    assert state["event_report"] == ""


def test_quality_gate_includes_expanded_analysts():
    assert REPORT_FIELDS["institution"] == "institution_report"
    assert REPORT_FIELDS["event"] == "event_report"
    assert ANALYST_NAMES["institution"] == "机构观点分析师"
    assert ANALYST_NAMES["event"] == "事件窗口分析师"
    prompt = _build_review_prompt({}, "2026-06-28", "600519")
    assert "机构观点分析师" in prompt
    assert "事件窗口分析师" in prompt


def test_graph_setup_registers_expanded_analyst_nodes(monkeypatch):
    import tradingagents.graph.setup as setup_module

    monkeypatch.setattr(setup_module, "StateGraph", lambda _state_type: DummyWorkflow())
    graph_setup = GraphSetup(
        quick_thinking_llm=object(),
        deep_thinking_llm=object(),
        tool_nodes={name: object() for name in ["institution", "event"]},
        conditional_logic=DummyConditionalLogic(),
    )
    workflow = graph_setup.setup_graph(["institution", "event"])
    assert "Institution Analyst" in workflow.nodes
    assert "tools_institution" in workflow.nodes
    assert "Event Analyst" in workflow.nodes
    assert "tools_event" in workflow.nodes
