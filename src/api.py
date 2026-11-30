import sys
from pathlib import Path
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

ROOT_DIR = str(Path(__file__).resolve().parent.parent)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from src.graph import support_graph

app = FastAPI(
    title='SwiftPay Wallet Support Agent API',
    description='Fintech AI support agent with policy retrieval, transaction lookup, and mandatory human escalation.',
    version='1.0.0',
)

class SupportQueryRequest(BaseModel):
    user_message: str = Field(..., min_length=1, description='Customer support message')

class SupportQueryResponse(BaseModel):
    response: str
    tx_id: str | None = None
    needs_escalation: bool
    escalation_reasons: list[str] = []
    ticket_id: str | None = None

@app.get('/health')
def health_check() -> dict:
    return {'status': 'ok', 'service': 'swiftpay-wallet-support-agent'}

@app.post('/support/query', response_model=SupportQueryResponse)
def handle_support_query(payload: SupportQueryRequest) -> SupportQueryResponse:
    try:
        result = support_graph.invoke({'user_message': payload.user_message})
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f'Agent execution failed: {exc}') from exc

    return SupportQueryResponse(
        response=result.get('response', ''),
        tx_id=result.get('tx_id'),
        needs_escalation=bool(result.get('needs_escalation', False)),
        escalation_reasons=result.get('escalation_reasons') or [],
        ticket_id=result.get('ticket_id'),
    )
