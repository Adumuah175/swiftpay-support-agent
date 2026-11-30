# SwiftPay Wallet Support Agent

A fintech customer support agent built with **LangGraph**, **LangChain**, **Groq**, and **FastAPI** that retrieves wallet policies, inspects transaction records, and enforces mandatory human escalation for security, fraud, compliance, or overdue reversal cases.

## Architecture
- **`src/rag.py`** (`PolicyKnowledgeBase`): Loads and chunks `data/wallet_policies.md` and scores relevant policy rules for incoming customer queries.
- **`src/tools.py`** (`TransactionLookupTool`): Extracts transaction IDs (`SWP-XXXX`), retrieves mock records from `data/transactions.json`, and evaluates deterministic escalation rules (fraud/security keywords, `Held` status, failed transfers over $500, overdue reversals, or explicit requests for a human agent).
- **`src/graph.py`** (`support_graph`): Orchestrates a LangGraph state machine (`inspect` -> conditional route -> `respond` or `escalate`) powered by Groq chat models.
- **`src/api.py`** (`app`): Exposes `/health` and `/support/query` via FastAPI.

## Setup
1. Create and activate a virtual environment, then install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Configure your `.env` file:
   ```env
   GROQ_API_KEY=your_groq_api_key_here
   LLM_MODEL=openai/gpt-oss-120b
   CHROMA_DB_DIR=./chroma_db
   ```
3. Run the FastAPI server:
   ```bash
   uvicorn src.api:app --host 127.0.0.1 --port 8000 --reload
   ```

## API Endpoints
- `GET /health` — Service health check.
- `POST /support/query` — Accepts `{"user_message": "..."}` and returns the agent response, detected `tx_id`, `needs_escalation`, `escalation_reasons`, and generated `ticket_id` when escalated.

## n8n Workflow & Telegram Escalation

The repository includes an n8n orchestration workflow at `n8n/swiftpay-support-agent-router.json` that connects to the FastAPI backend and handles automated vs. escalated responses:

1. **Query FastAPI**: Sends a `POST` request to `http://127.0.0.1:8000/support/query` with the customer message.
2. **Conditional Routing (`If` node)**: Evaluates whether escalation is triggered (`needs_escalation`).
   - **False branch (`Edit Fields1`)**: Handles standard/automated support responses.
   - **True branch (`Edit Fields` -> `Send a text message`)**: Formats ticket ID, transaction ID, escalation reason, and drafted reply—stripping stray `^` and leading `=` characters and standardizing greetings—before sending an alert to Telegram.

### Importing the n8n Workflow
1. Open n8n and import `n8n/swiftpay-support-agent-router.json`.
2. Attach your Telegram bot credential to the **Send a text message** node.
3. Replace `<YOUR_TELEGRAM_CHAT_ID>` in the Telegram node with your target chat ID before running.

## Visual Walkthrough

### n8n Orchestration & Escalation Flow
![SwiftPay Support Agent Router Workflow](screenshots/n8n-workflow.png)

### Telegram Escalation Alert
![SwiftPay Escalation Bot Telegram Alert](screenshots/telegram-escalation.png)
