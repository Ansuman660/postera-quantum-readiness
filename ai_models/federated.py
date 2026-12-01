"""Federated simulation: FedAvg over node-local logistic regressions. Only weights leave a node."""
import numpy as np
def make_node(seed, n=200):
    r = np.random.default_rng(seed); X = r.normal(size=(n, 4))
    return X, (X @ [1.5, 1, .8, -1] + r.normal(0, .5, n) > 0).astype(float)
def local_train(w, X, y, lr=.1, epochs=20):
    for _ in range(epochs): w = w - lr * X.T @ (1/(1+np.exp(-X@w)) - y) / len(y)
    return w
def fed_round(gw, seeds):
    new = np.mean([local_train(gw.copy(), *make_node(s)) for s in seeds], axis=0)
    X, y = make_node(999)
    return new, float((((1/(1+np.exp(-X@new))) > .5) == y).mean())
