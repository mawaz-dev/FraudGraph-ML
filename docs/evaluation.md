# Evaluation protocol

Train on the first 60%, fit all preprocessing there, select the threshold maximizing validation F1 on the next 20%, and score the final 20% once. Equal F1 candidates prefer the larger threshold. Classification uses score >= threshold. ROC AUC uses grouped trapezoids; average precision is the sum of recall increments weighted by precision, grouping ties. Precision and recall return zero for zero denominators; ROC AUC and average precision are null when either class is absent. Fixed equal-width bins include 1.0 in the final bin and empty bins report null means. Brier score measures squared probability error, not evidence of financial reliability.

The test suite flips only held-out labels to verify that model parameters and threshold remain unchanged. Do not use this simulator for credit, account blocking or actual investigations.
