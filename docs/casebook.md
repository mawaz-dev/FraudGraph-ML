# Explainable casebook

For feature x, standardized value z=(x-mean)/scale and learned weight w, its contribution to log-odds is z*w. The intercept plus all contributions exactly reconstructs the logit, and sigmoid(logit) reconstructs the score. The report sorts by absolute contribution; contributions are not causal effects, regulatory explanations, or evidence of fraud. Negative contributions lower model logit; positive contributions raise it.

Each held-out case includes the eight most recent distinct transactions touching either endpoint before its timestamp. Context edges are deduplicated, do not expose any labels, and do not include the current transaction or future transactions. They are contextual evidence from the simulator, not an assertion that a particular account is suspicious. The only labels shown are simulated ground truth for the held-out cases.
