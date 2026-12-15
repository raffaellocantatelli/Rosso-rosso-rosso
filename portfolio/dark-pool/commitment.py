"""commitment.py — commit-reveal for order details.

This replaces the v0 "ZKP", which was a random string and proved nothing.

A commitment is SHA-256(salt || canonical order). Before trading, a participant
can publish only the commitment; after trading, revealing (salt, order) lets
anyone check that the order was not changed afterwards.

  * hiding:  without the 32-byte random salt, the hash reveals nothing
             practical about the order;
  * binding: finding a different order with the same hash would require a
             SHA-256 collision.

This is NOT a zero-knowledge proof: the reveal discloses the whole order. It
proves "this is what I committed to", not "my order satisfies X without
showing it". Real ZK (e.g. circom, noir) is out of scope for this project.
"""
from __future__ import annotations

import hashlib
import hmac
import secrets
from decimal import Decimal


def _canonical(owner: str, pair: str, side: str, order_type: str, quantity, price) -> bytes:
    def num(x) -> str:
        if x is None:
            return "-"
        return format(Decimal(str(x)).normalize(), "f")

    fields = [owner, pair, str(side), str(order_type), num(quantity), num(price)]
    for f in fields[:4]:
        if "|" in f:
            raise ValueError("fields must not contain '|'")
    return "|".join(fields).encode()


def commit(owner, pair, side, order_type, quantity, price=None, salt: bytes | None = None):
    """Return (commitment_hex, salt). Keep the salt secret until reveal."""
    salt = secrets.token_bytes(32) if salt is None else salt
    digest = hashlib.sha256(salt + _canonical(owner, pair, side, order_type, quantity, price))
    return digest.hexdigest(), salt


def verify(commitment_hex: str, salt: bytes, owner, pair, side, order_type, quantity, price=None) -> bool:
    expected, _ = commit(owner, pair, side, order_type, quantity, price, salt=salt)
    return hmac.compare_digest(expected, commitment_hex)
