import json
import re
from pathlib import Path


class TransactionLookupTool:
    def __init__(self, tx_path: str = "data/transactions.json"):
        self.tx_path = Path(tx_path)
        self.transactions = self._load_transactions()

    def _load_transactions(self) -> list[dict]:
        if not self.tx_path.exists():
            return []
        return json.loads(self.tx_path.read_text(encoding="utf-8"))

    def extract_tx_id(self, text: str) -> str | None:
        match = re.search(r"\bSWP-\d+\b", text.upper())
        return match.group(0) if match else None

    def lookup_by_id(self, tx_id: str) -> dict | None:
        target = tx_id.strip().upper()
        for tx in self.transactions:
            if tx.get("tx_id", "").upper() == target:
                return tx
        return None

    def evaluate_escalation(self, message: str, tx: dict | None = None) -> tuple[bool, list[str]]:
        reasons = []
        msg_lower = message.lower()

        high_risk_keywords = [
            "fraud", "scam", "phishing", "stolen", "hacked", "unauthorized",
            "unfreeze", "unlock", "frozen", "locked account", "human agent", "speak to a human"
        ]
        if any(kw in msg_lower for kw in high_risk_keywords):
            reasons.append("Security, account lock, fraud, or explicit human request mentioned.")

        if tx:
            status = str(tx.get("status", "")).lower()
            amount = float(tx.get("amount_usd", 0.0))
            if status == "held":
                reasons.append(f"Transaction {tx['tx_id']} is in 'Held' status for compliance review.")
            if status == "failed" and amount > 500:
                reasons.append(f"Failed transaction {tx['tx_id']} exceeds $500 USD ^(${amount:.2f}^).")
            if status == "failed" and "overdue" in str(tx.get("notes", "")).lower():
                reasons.append(f"Failed transaction {tx['tx_id']} reversal is overdue ^(^> 2 hours^).")

        return (len(reasons) > 0, reasons)
