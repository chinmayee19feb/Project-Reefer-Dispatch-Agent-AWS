"""Phase 5 — the ReAct loop as a LangGraph state machine: reason -> (tool) -> reason -> answer."""
import os
from pathlib import Path
from typing import Annotated, TypedDict
from dotenv import load_dotenv
from langchain_core.messages import BaseMessage, SystemMessage
from langgraph.graph import StateGraph, START
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.checkpoint.memory import MemorySaver

from src.agent_tools import query_telemetry_database, get_live_corridor_conditions, search_compliance_sop

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
PROMPT_FILE = ROOT / "src" / "prompts" / "system_prompt.txt"
TOOLS = [query_telemetry_database, get_live_corridor_conditions, search_compliance_sop]

# ---------- 1. state: the conversation, appended to, never overwritten ----------
class DispatchState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]

# ---------- 2. the reasoner LLM, chosen by one env var ----------
def build_llm():
    choice = os.getenv("AGENT_LLM", "ollama").lower()
    if choice == "demo":
        from demo.scripted_llm import ScriptedChatModel   # replays a fixed ReAct sequence; no model, no key
        return ScriptedChatModel()
    if choice == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(model="gpt-4o", temperature=0)
    if choice == "deepseek":
        from langchain_openai import ChatOpenAI          # DeepSeek speaks the OpenAI protocol
        return ChatOpenAI(model=os.getenv("DEEPSEEK_MODEL", "deepseek-flash"), temperature=0, max_tokens=2048,
                          api_key=os.environ["DEEPSEEK_API_KEY"], base_url="https://api.deepseek.com")
    from langchain_ollama import ChatOllama               # free and local; no key
    return ChatOllama(model=os.getenv("OLLAMA_MODEL", "qwen2.5:7b"), temperature=0)

llm_with_tools = build_llm().bind_tools(TOOLS)

# ---------- 3. nodes and edges ----------
def reasoner(state: DispatchState) -> dict:
    """One LLM turn. The reply either carries tool_calls (-> tools) or a final answer (-> END)."""
    system = SystemMessage(content=PROMPT_FILE.read_text(encoding="utf-8"))   # re-read each turn: edits apply at once
    reply = llm_with_tools.invoke([system] + state["messages"])
    return {"messages": [reply]}

graph = StateGraph(DispatchState)
graph.add_node("reasoner", reasoner)
graph.add_node("tools", ToolNode(TOOLS))
graph.add_edge(START, "reasoner")
graph.add_conditional_edges("reasoner", tools_condition)  # tool_calls present? -> "tools"; otherwise -> END
graph.add_edge("tools", "reasoner")                       # tool results always go back to the reasoner

dispatch_agent = graph.compile(checkpointer=MemorySaver())  # memory per thread_id, in RAM

# ---------- 4. terminal test loop ----------
if __name__ == "__main__":
    config = {"configurable": {"thread_id": "cli-session"}}
    while (question := input("\ndispatcher > ").strip()) not in ("", "exit", "quit"):
        for step in dispatch_agent.stream({"messages": [("user", question)]}, config=config, stream_mode="updates"):
            for node, update in step.items():
                for msg in update["messages"]:
                    if node == "tools":
                        print(f"  [tool:{msg.name}] {str(msg.content)[:160]}")
                    elif msg.content:
                        print(f"\n{msg.content}")
