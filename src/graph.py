import os
import uuid
from typing import TypedDict
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_groq import ChatGroq
from langgraph.graph import END, StateGraph
from src.rag import PolicyKnowledgeBase
from src.tools import TransactionLookupTool

load_dotenv()

class SupportState(TypedDict):
    user_message: str
    tx_id: str | None
    transaction: dict | None
    policy_context: str
    needs_escalation: bool
    escalation_reasons: list[str]
    ticket_id: str | None
    response: str

kb = PolicyKnowledgeBase()
tl = TransactionLookupTool()

def _get_llm() -> ChatGroq:
    api_key = os.getenv('GROQ_API_KEY', '').strip()
    model = os.getenv('LLM_MODEL', 'llama-3.3-70b-versatile').strip()
    return ChatGroq(api_key=api_key, model=model, temperature=0.2)

def inspect_request(state: SupportState) -> dict:
    msg = state['user_message']
    tx_id = tl.extract_tx_id(msg)
    tx = tl.lookup_by_id(tx_id) if tx_id else None
    hits = kb.search(msg, top_k=2)
    policy_text = '\n\n'.join(h['content'] for h in hits) if hits else 'No policy match.'
    needs_esc, reasons = tl.evaluate_escalation(msg, tx)
    return {
        'tx_id': tx_id,
        'transaction': tx,
        'policy_context': policy_text,
        'needs_escalation': needs_esc,
        'escalation_reasons': reasons,
    }

def route_after_inspect(state: SupportState) -> str:
    return 'escalate' if state.get('needs_escalation') else 'respond'

def respond_with_policy(state: SupportState) -> dict:
    llm = _get_llm()
    tx_info = str(state['transaction']) if state.get('transaction') else 'None provided or found.'
    sys_prompt = (
        'You are the SwiftPay Wallet AI Support Agent. Answer concisely, accurately, and politely '
        'using ONLY the provided SwiftPay policy context and transaction record. Do not invent facts.\n\n'
        f'POLICY CONTEXT:\n{state["policy_context"]}\n\n'
        f'TRANSACTION RECORD:\n{tx_info}'
    )
    ai_msg = llm.invoke([SystemMessage(content=sys_prompt), HumanMessage(content=state['user_message'])])
    return {'response': ai_msg.content, 'ticket_id': None}

def escalate_ticket(state: SupportState) -> dict:
    ticket_id = f'ESC-{uuid.uuid4().hex[:6].upper()}'
    reasons_fmt = '; '.join(state.get('escalation_reasons') or ['Compliance or security review required'])
    tx_info = str(state['transaction']) if state.get('transaction') else 'No specific transaction ID attached.'
    llm = _get_llm()
    sys_prompt = (
        'You are the SwiftPay Wallet AI Support Agent handling a MANDATORY HUMAN ESCALATION. '
        'Acknowledge the customer calmly, explain that a human specialist ticket has been created, '
        'and summarize the policy/transaction facts without overpromising manual overrides.\n\n'
        f'TICKET ID: {ticket_id}\nESCALATION REASONS: {reasons_fmt}\n'
        f'POLICY CONTEXT:\n{state["policy_context"]}\n\nTRANSACTION RECORD:\n{tx_info}'
    )
    ai_msg = llm.invoke([SystemMessage(content=sys_prompt), HumanMessage(content=state['user_message'])])
    return {'ticket_id': ticket_id, 'response': ai_msg.content}

workflow = StateGraph(SupportState)
workflow.add_node('inspect', inspect_request)
workflow.add_node('respond', respond_with_policy)
workflow.add_node('escalate', escalate_ticket)
workflow.set_entry_point('inspect')
workflow.add_conditional_edges('inspect', route_after_inspect, {'escalate': 'escalate', 'respond': 'respond'})
workflow.add_edge('respond', END)
workflow.add_edge('escalate', END)

support_graph = workflow.compile()
