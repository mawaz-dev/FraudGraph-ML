# Temporal graph features

Accounts are nodes and each observed transfer is a directed edge. The online graph keeps edge frequencies, incoming/outgoing degrees, distinct neighbor sets, cumulative sender amounts and timestamp queues. At event time t, read only state from events with time less than t, prune timestamps older than t-60 minutes (inclusive boundary), compute the feature vector, then update graph state. Labels are carried only in FeatureRow for supervision, never added to history. Cold-start degree/counts are zero and the amount ratio defaults to one before log1p.

The amount and ratio are log transformed. Shared neighbors describe earlier two-hop paths sender → intermediate → receiver. Tests use hand-calculated graphs, exact window boundaries, prefix invariance and label permutation invariance. This implementation uses in-memory history; it is not suitable for unbounded high-volume production streams.
