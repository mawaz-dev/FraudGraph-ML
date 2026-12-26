"""Online directed graph features from transactions strictly before each event."""
from collections import Counter, defaultdict, deque
from dataclasses import dataclass
import math
from fraudgraph.data import Transaction, validate_stream

FEATURES = ("log_amount", "sender_prior_out", "receiver_prior_in",
            "sender_unique_receivers", "receiver_unique_senders",
            "pair_prior", "reverse_prior", "sender_recent_out",
            "receiver_recent_in", "shared_neighbors", "sender_amount_ratio")

@dataclass(frozen=True)
class FeatureRow:
    tx_id: str
    minute: int
    values: tuple[float, ...]
    label: int

class GraphHistory:
    def __init__(self, window_minutes=60):
        if not isinstance(window_minutes, int) or window_minutes < 1:
            raise ValueError("window must be positive")
        self.window = window_minutes
        self.out = Counter()
        self.inc = Counter()
        self.pairs = Counter()
        self.destinations = defaultdict(set)
        self.sources = defaultdict(set)
        self.amounts = Counter()
        self.recent_out = defaultdict(deque)
        self.recent_in = defaultdict(deque)
        self.last = -1
        self.ids = set()

    def _prune(self, q, minute):
        while q and q[0] < minute - self.window:
            q.popleft()

    def observe(self, tx: Transaction):
        """Calculate features, then update state (no label enters state)."""
        if tx.minute <= self.last or tx.tx_id in self.ids:
            raise ValueError("events must be unique and chronological")
        s, r = tx.sender, tx.receiver
        oq, iq = self.recent_out[s], self.recent_in[r]
        self._prune(oq, tx.minute)
        self._prune(iq, tx.minute)
        prior = self.out[s]
        mean = self.amounts[s] / prior if prior else tx.amount_cents
        values = (math.log1p(tx.amount_cents), prior, self.inc[r],
                  len(self.destinations[s]), len(self.sources[r]),
                  self.pairs[s,r], self.pairs[r,s], len(oq), len(iq),
                  len(self.destinations[s] & self.sources[r]),
                  math.log1p(tx.amount_cents / mean))
        self.out[s] += 1
        self.inc[r] += 1
        self.amounts[s] += tx.amount_cents
        self.pairs[s,r] += 1
        self.destinations[s].add(r)
        self.sources[r].add(s)
        oq.append(tx.minute)
        iq.append(tx.minute)
        self.ids.add(tx.tx_id)
        self.last = tx.minute
        return FeatureRow(tx.tx_id, tx.minute, tuple(map(float, values)), tx.label)

def extract(rows, window_minutes=60):
    history = GraphHistory(window_minutes)
    return [history.observe(tx) for tx in validate_stream(list(rows))]
