# Logistic baseline

The classifier is a binary logistic regression implemented with stable sigmoid, batch gradient descent and L2 regularization on feature weights (not the intercept). Each feature is standardized using training-only population mean and standard deviation; a constant feature gets scale 1. Default optimization: 200 epochs, learning rate 0.3, L2 penalty 0.01.

The chronological split is 60/20/20. Feature history flows forward exactly once; earlier observed validation events can be context for subsequent test events, but their labels and features are not used to fit the model or scaler. The final test partition is not scored by the baseline CLI. Synthetic labels and simulated account patterns do not establish external predictive validity.
