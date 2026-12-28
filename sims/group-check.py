"""Small real group round with XOR noise. Checks what the group simulation takes for granted."""
import numpy as np
rng = np.random.default_rng(1); k, L = 12, 64
def pads():
    p = rng.integers(0, 256, (k, k, L), np.uint8); p = np.triu(p.transpose(2, 0, 1), 1).transpose(1, 2, 0); return p ^ p.transpose(1, 0, 2)
xor = lambda a: np.bitwise_xor.reduce(a, axis=0)
for _ in range(500):
    P = pads(); assert (P == P.transpose(1, 0, 2)).all()
    order = rng.permutation(k); n = rng.integers(0, k - 1); spies, honest = order[:n], order[n:]; s = honest[0]
    tx = rng.integers(0, 256, L, np.uint8); C = np.array([xor(P[i]) for i in range(k)]); C[s] ^= tx
    assert (xor(C) == tx).all()                                     # everybody reads the tx
    if n:
        jam = rng.integers(1, 256, L, np.uint8); D = C.copy(); D[spies[0]] ^= jam
        assert (xor(D) != tx).any() and (xor(D) ^ jam == tx).all()  # jammed for the others, readable for the spy
        D = np.delete(C, spies[0], 0); assert (xor(D) ^ xor(P[spies[0]]) == tx).all()     # same if the spy sends nothing
    for t in honest[1:]:                                            # any other honest member explains all the spies saw
        Q = P.copy(); Q[s, t] ^= tx; Q[t, s] ^= tx; C2 = np.array([xor(Q[i]) for i in range(k)]); C2[t] ^= tx
        assert (C2 == C).all() and (Q[spies] == P[spies]).all()
print("ok: spies see the same whichever honest member sent; a spy can read a tx and still ruin the round")
