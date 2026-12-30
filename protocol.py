"""Shared transfer encoding and receiver for the single-process experiment."""
import hmac
import json

import ascon

VARIANTS = ("Ascon-Mac", "Ascon-Maca")


def transfer(amount, tx_id="T001", payee="Bob"):
    data = dict(sender="Alice", recipient=payee, amount_TWD=amount, id=tx_id)
    return json.dumps(data, sort_keys=True, separators=(",", ":")).encode("utf-8")

def receive(variant, key, message, tag, seen=None):
    # 驗證失敗的交易不能占用編號。
    expected = ascon.mac(key, message, variant=variant, taglength=16)
    if not hmac.compare_digest(expected, tag):
        return "invalid"
    # None 代表停用查重，空集合則代表尚未接受任何編號。
    if seen is not None:
        tx_id = json.loads(message)["id"]
        if tx_id in seen:
            return "duplicate"
        seen.add(tx_id)
    return "accept"
