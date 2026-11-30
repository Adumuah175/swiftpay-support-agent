import re
from pathlib import Path

class PolicyKnowledgeBase:
    def __init__(self, policy_path: str = 'data/wallet_policies.md'):
        self.policy_path = Path(policy_path)
        self.chunks = self._load_and_chunk()

    def _tokenize(self, text: str) -> list[str]:
        return re.findall(r'[a-z0-9$]+', text.lower())

    def _load_and_chunk(self) -> list[dict]:
        if not self.policy_path.exists():
            return []
        raw = self.policy_path.read_text(encoding='utf-8')
        sections = re.split(r'\n##\s+', raw)
        chunks = []
        for idx, sec in enumerate(sections):
            text = sec.strip()
            if not text:
                continue
            if idx > 0:
                text = '## ' + text
            title = text.splitlines()[0].lstrip('# ').strip()
            chunks.append({'id': f'policy_{idx}', 'title': title, 'content': text, 'tokens': set(self._tokenize(text))})
        return chunks

    def search(self, query: str, top_k: int = 2) -> list[dict]:
        q_tokens = set(self._tokenize(query))
        if not q_tokens or not self.chunks:
            return []
        scored = []
        q_low = query.lower()
        for chunk in self.chunks:
            overlap = len(q_tokens.intersection(chunk['tokens']))
            bonus = 0
            if any(k in q_low for k in ['limit', 'tier', 'kyc', 'verify', 'balance']) and 'tier' in chunk['content'].lower():
                bonus += 2
            if any(k in q_low for k in ['fee', 'cost', 'charge', 'remittance', 'bank', 'momo']) and 'fee' in chunk['content'].lower():
                bonus += 2
            if any(k in q_low for k in ['pending', 'failed', 'held', 'reversal', 'hold']) and 'pending' in chunk['content'].lower():
                bonus += 2
            if any(k in q_low for k in ['fraud', 'hack', 'stolen', 'freeze', 'unlock', 'human', 'agent', 'escalat']) and 'escalation' in chunk['content'].lower():
                bonus += 3
            scored.append((overlap + bonus, chunk['title'], chunk['content']))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [{'title': t, 'content': c, 'score': s} for s, t, c in scored[:top_k]]
