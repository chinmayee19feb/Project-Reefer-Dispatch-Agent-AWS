"""A scripted stand-in for the reasoner LLM, used only when AGENT_LLM=demo.

It is NOT a language model: it replays a fixed ReAct sequence so the real LangGraph loop, the real
tools and the real UI can be exercised without an API key. Each step is chosen by how many tool
results have come back since the dispatcher's last question.
"""
from typing import Any
from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult

DEMO_QUESTION = "Which shipments near Los Angeles are running warm, and what does the SOP say I should do?"

FLEET_SQL = ("SELECT TOP 5 event_time, latitude, longitude, temperature_c, cargo_condition, risk_class, delay_probability "
             "FROM FDE_views.vw_active_fleet WHERE latitude BETWEEN 33.5 AND 34.3 AND longitude BETWEEN -118.6 AND -117.7 "
             "ORDER BY temperature_c DESC")

FINAL_ANSWER = """### Summary
Two shipments on the Los Angeles / Long Beach corridor are above the 4.0 °C limit: one at **6.8 °C** (High Risk, delay probability 0.72) and one at **5.1 °C**. Outside air is 31.6 °C and port congestion is 7.4, so both the cold-chain and the port-congestion rules apply.

### Evidence
| location | temperature | risk class | conditions |
|---|---|---|---|
| 33.77, -118.19 (Long Beach) | 6.8 °C | High Risk · delay 0.72 | air 31.6 °C · congestion 7.4 |
| 33.94, -118.08 | 5.1 °C | Moderate Risk · delay 0.41 | air 31.6 °C · congestion 7.4 |

### Action plan
1. Declare a cold-chain breach on both shipments: contact the drivers now and restart the auxiliary cooling units [cold_chain_incident_SOP.md].
2. If either delay to destination exceeds one hour, divert to the nearest emergency cold-storage facility [cold_chain_incident_SOP.md].
3. Port congestion is above 7.0: do not hold freight at the port — route both via the inland overflow depot [cold_chain_incident_SOP.md].
4. The 6.8 °C shipment is High Risk with delay probability above 0.65: escalate to the Tier 2 Logistics Manager [cold_chain_incident_SOP.md]."""

SOP_ONLY_ANSWER = """### Summary
The SOP sets a 0.0–4.0 °C band for fresh perishables; anything above 4.0 °C is a cold-chain breach. Escalation to Tier 2 is triggered by a High Risk classification combined with a delay probability above 0.65.

### Action plan
1. Tier 1 — the dispatcher on shift handles breaches and congestion using sections 1 and 2 [cold_chain_incident_SOP.md].
2. Tier 2 — High Risk shipments with delay probability above 0.65 go to the Tier 2 Logistics Manager, who may reroute or cancel [cold_chain_incident_SOP.md]."""


def _call(name: str, args: dict, n: int) -> AIMessage:
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": f"demo-call-{n}", "type": "tool_call"}])


class ScriptedChatModel(BaseChatModel):
    """Replays: fleet query -> corridor weather -> SOP lookup -> cited answer (or SOP -> answer for rule questions)."""

    @property
    def _llm_type(self) -> str:
        return "scripted-demo"

    def bind_tools(self, tools, **kwargs):          # the graph binds the tools; the script already knows them
        return self

    def _generate(self, messages: list[BaseMessage], stop: list[str] | None = None,
                  run_manager: CallbackManagerForLLMRun | None = None, **kwargs: Any) -> ChatResult:
        last_q = max(i for i, m in enumerate(messages) if isinstance(m, HumanMessage))
        question = str(messages[last_q].content)
        done = sum(isinstance(m, ToolMessage) for m in messages[last_q:])
        rule_only = any(w in question.lower() for w in ("tier", "escalat", "rule", "limit")) and "shipment" not in question.lower()
        if rule_only:
            steps = [_call("search_compliance_sop", {"question": question}, 1), AIMessage(content=SOP_ONLY_ANSWER)]
        else:
            steps = [_call("query_telemetry_database", {"sql": FLEET_SQL}, 1),
                     _call("get_live_corridor_conditions", {"latitude": 33.77, "longitude": -118.19}, 2),
                     _call("search_compliance_sop", {"question": "temperature breach above 4 C, port congestion and escalation tiers"}, 3),
                     AIMessage(content=FINAL_ANSWER)]
        reply = steps[min(done, len(steps) - 1)]
        return ChatResult(generations=[ChatGeneration(message=reply)])
