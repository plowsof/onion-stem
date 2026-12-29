"""usage: onion-vector.py   Hashes that the C++ unit test must reproduce with the same made-up random bytes."""
import hashlib, struct
from onion import *
def make():
    n = [0]
    def rand(size):
        n[0] += 1; return b"".join(hashlib.blake2b(struct.pack("<QQ", n[0], i)).digest() for i in range(size // 64 + 1))[:size]
    return rand
for name, tx in (("decoy", None), ("1 byte", b"x"), ("2000 bytes", b"y" * 2000), ("largest", b"z" * MAX_TX)):
    rand = make(); privs = [Priv.from_private_bytes(rand(32)) for _ in range(HOPS)]
    route = [(bytes([i + 1]) * 18, p.public_key().public_bytes_raw()) for i, p in enumerate(privs)]
    p = build(route, tx, rand=rand)[1]; print(name, hashlib.blake2b(p, digest_size=32).hexdigest())
print("key id", key_id(route[0][1]).hex())
