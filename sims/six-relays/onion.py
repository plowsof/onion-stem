"""Reference code for the onion stem packet format. For checking the spec, not for real use."""
import hashlib, os, struct
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey as Priv, X25519PublicKey as Pub
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms

PACKET, HOPS, HDR = 16384, 6, 96
BODY = PACKET - 56                    # packet = A (32) | tag (16) | puzzle nonce (8) | body
MAX_TX = BODY - HOPS * HDR
RELAY, EXIT, DROP = 1, 2, 3

def h(n, name, *parts):
    s = hashlib.blake2b(digest_size=n, person=name)
    for p in parts: s.update(p)
    return s.digest()

def key_id(K): return h(8, b"monero_onion_id", K)

def keys(secret, A, K):
    k = h(64, b"monero_onion_kdf", secret, A, K)
    return k[:32], k[32:]

def stream(key, n):
    return Cipher(algorithms.ChaCha20(key, bytes(16)), None).encryptor().update(bytes(n))

def xor(a, b): return (int.from_bytes(a, "big") ^ int.from_bytes(b, "big")).to_bytes(len(a), "big")

def tag(key, body): return hashlib.blake2b(body, digest_size=16, key=key, person=b"monero_onion_mac").digest()

def challenge(K, packet): return h(32, b"monero_onion_pow", K, packet[:48])

def build(route, tx, solve=lambda c: 0, rand=os.urandom):
    """route: [(18-byte address, onion key)] entry first. tx=None makes a decoy. Returns (nonce, packet)."""
    assert len(route) == HOPS and (tx is None or len(tx) <= MAX_TX)
    eph = [Priv.from_private_bytes(rand(32)) for _ in route]
    As = [e.public_key().public_bytes_raw() for e in eph]
    ks = [keys(e.exchange(Pub.from_public_bytes(K)), A, K) for e, A, (_, K) in zip(eph, As, route)]
    filler = b""                      # what the relays before the exit will have appended
    for k, _ in ks[:-1]:
        filler += bytes(HDR)
        filler = xor(filler, stream(k, BODY + HDR)[-len(filler):])
    kind = DROP if tx is None else EXIT
    data = tx or b""
    plain = struct.pack("<BI", kind, len(data)).ljust(HDR, b"\0") + data
    plain += rand(BODY - len(filler) - len(plain))
    body = xor(plain, stream(ks[-1][0], len(plain))) + filler
    for i in reversed(range(HOPS)):
        packet = As[i] + tag(ks[i][1], body); nonce = solve(challenge(route[i][1], packet))
        packet += struct.pack("<Q", nonce) + body
        if i == 0: return nonce, packet
        addr, K = route[i]
        head = struct.pack("<B18s8s", RELAY, addr, key_id(K)) + packet[:56]
        plain = head.ljust(HDR, b"\0") + body[:-HDR]
        body = xor(plain, stream(ks[i-1][0], BODY))

def peel(priv, packet):
    """Returns (RELAY, address, key id, nonce, next packet), (EXIT, tx) or (DROP,). Raises ValueError if invalid."""
    if len(packet) != PACKET: raise ValueError("size")
    A, t, body = packet[:32], packet[32:48], packet[56:]
    k, m = keys(priv.exchange(Pub.from_public_bytes(A)), A, priv.public_key().public_bytes_raw())
    if tag(m, body) != t: raise ValueError("tag")
    plain = xor(body + bytes(HDR), stream(k, BODY + HDR))
    head, rest = plain[:HDR], plain[HDR:]
    if head[0] == RELAY:
        _, addr, kid = struct.unpack("<B18s8s", head[:27]); nonce = struct.unpack("<Q", head[75:83])[0]
        return RELAY, addr, kid, nonce, head[27:83] + rest
    if head[0] == EXIT:
        n = struct.unpack("<I", head[1:5])[0]
        if n > MAX_TX: raise ValueError("length")
        return EXIT, rest[:n]
    if head[0] == DROP: return (DROP,)
    raise ValueError("type")

def test():
    seed = [0]
    def rand(n):                      # fixed bytes, so the test vector never changes
        seed[0] += 1
        return hashlib.shake_256(b"onion stem test %d" % seed[0]).digest(n)
    privs = [Priv.from_private_bytes(rand(32)) for _ in range(HOPS)]
    route = [(bytes([i + 1]) * 18, p.public_key().public_bytes_raw()) for i, p in enumerate(privs)]
    solve = lambda c: int.from_bytes(c[:8], "little")   # stands in for the puzzle
    for tx in (None, b"", b"x", rand(2000), rand(MAX_TX)):
        nonce, p = build(route, tx, solve, rand)
        first = p
        for i, priv in enumerate(privs):
            assert len(p) == PACKET and nonce == solve(challenge(route[i][1], p))
            for at in (0, 40, 56, 200, PACKET - 1):     # any changed byte is caught at once, except in the puzzle nonce (48 to 55)
                bad = bytearray(p); bad[at] ^= 1
                try: peel(priv, bytes(bad)); raise AssertionError(at)
                except ValueError: pass
            r = peel(priv, p)
            if i < HOPS - 1:
                assert r[:3] == (RELAY, route[i+1][0], key_id(route[i+1][1]))
                nonce, p = r[3], r[4]
        assert r == ((DROP,) if tx is None else (EXIT, tx))
        if tx == b"x": print("vector for tx 'x':", hashlib.blake2b(first, digest_size=32).hexdigest())
    try: build(route, bytes(MAX_TX + 1)); raise SystemExit("too large was accepted")
    except AssertionError: pass
    print("ok, largest tx", MAX_TX, "bytes")

if __name__ == "__main__": test()
