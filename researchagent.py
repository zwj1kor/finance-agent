from typing import Any, Callable, Dict, List, TypedDict

from langgraph.graph import END, START, StateGraph


class ResearchState(TypedDict, total=False):
    """Shared state passed between agents in the LangGraph workflow."""

    query: str
    tasks: List[str]
    research_notes: str
    analysis: str
    draft_report: str
    report: str


# This function is injected from main.py so agent code stays simple and reusable.
_generate_text: Callable[[str], str] | None = None


def set_text_generator(generator_fn: Callable[[str], str]) -> None:
    """Register the text generation function used by all agents."""

    global _generate_text
    _generate_text = generator_fn


def _llm(prompt: str) -> str:
    """Small helper to safely call the shared text generator."""

    if _generate_text is None:
        raise RuntimeError("Text generator is not initialized. Call set_text_generator() first.")
    return _generate_text(prompt)


# -----------------------------
# Agent implementations
# -----------------------------
def planner_agent(state: ResearchState) -> Dict[str, Any]:
    """Planner Agent: breaks the user query into concrete research tasks."""

    prompt = (
        "You are a planning agent. Break this user request into 4-6 concise research tasks.\n"
        f"User request: {state['query']}\n"
        "Return only a numbered list."
    )
    tasks_text = _llm(prompt)
    tasks = [line.strip(" -\t") for line in tasks_text.splitlines() if line.strip()]
    return {"tasks": tasks}


def research_agent(state: ResearchState) -> Dict[str, Any]:
    """Research Agent: simulates information retrieval from multiple sources."""

    prompt = (
        "You are a research agent. Simulate collecting relevant findings for these tasks.\n"
        f"Tasks: {state.get('tasks', [])}\n"
        "Provide structured bullet points with short evidence notes."
    )
    research_notes = _llm(prompt)
    return {"research_notes": research_notes}


def analysis_agent(state: ResearchState) -> Dict[str, Any]:
    """Analysis Agent: identifies trends, risks, and key conclusions."""

    prompt = (
        "You are an analysis agent. Analyze the research notes and extract key insights, "
        "patterns, and strategic implications.\n"
        f"Research notes:\n{state.get('research_notes', '')}"
    )
    analysis = _llm(prompt)
    return {"analysis": analysis}


def writer_agent(state: ResearchState) -> Dict[str, Any]:
    """Writer Agent: drafts a coherent research report for the user."""

    prompt = (
        "You are a professional report writer. Create a clear research report with headings.\n"
        f"Original query: {state.get('query', '')}\n"
        f"Tasks: {state.get('tasks', [])}\n"
        f"Analysis:\n{state.get('analysis', '')}\n"
        "Include an executive summary and actionable recommendations."
    )
    draft_report = _llm(prompt)
    return {"draft_report": draft_report}


def critic_agent(state: ResearchState) -> Dict[str, Any]:
    """Critic Agent: improves quality, clarity, and completeness of the draft."""

    prompt = (
        "You are a critical editor. Improve the draft report for accuracy, structure, and clarity.\n"
        "Return the final polished report only.\n"
        f"Draft report:\n{state.get('draft_report', '')}"
    )
    report = _llm(prompt)
    return {"report": report}


# -----------------------------
# LangGraph workflow
# -----------------------------
def build_workflow():
    """Build and compile the multi-agent workflow graph."""

    graph = StateGraph(ResearchState)

    graph.add_node("planner", planner_agent)
    graph.add_node("research", research_agent)
    graph.add_node("analysis", analysis_agent)
    graph.add_node("writer", writer_agent)
    graph.add_node("critic", critic_agent)

    graph.add_edge(START, "planner")
    graph.add_edge("planner", "research")
    graph.add_edge("research", "analysis")
    graph.add_edge("analysis", "writer")
    graph.add_edge("writer", "critic")
    graph.add_edge("critic", END)

    return graph.compile()
