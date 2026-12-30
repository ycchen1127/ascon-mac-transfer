"""Ten scenarios per variant. Cases using the same set are sequential."""
import secrets

import ascon
from protocol import receive, transfer


def run_cases(variant, key, amount, *, verbose=True):
    message = transfer(amount)
    tag = ascon.mac(key, message, variant=variant)
    new = transfer(amount, "T002")
    new_tag = ascon.mac(key, new, variant=variant)
    seen = set()
    # A repeated message is authentic. Detecting reuse needs additional state.
    cases = [
        ("amount changed", "金額改成十倍", key, transfer(10*amount), tag, seen, "invalid"),
        ("recipient changed", "收款人改為 Carol", key, transfer(amount, payee="Carol"), tag, seen, "invalid"),
        ("id changed", "更改交易編號，沿用原標籤", key, new, tag, seen, "invalid"),
        ("wrong key", "錯誤金鑰", secrets.token_bytes(16), message, tag, seen, "invalid"),
        ("MAC only: first", "只驗 MAC，首次送達", key, message, tag, None, "accept"),
        ("MAC only: repeated", "只驗 MAC，原樣重送", key, message, tag, None, "accept"),
        ("MAC + ID: first", "驗 MAC 並查編號，首次送達", key, message, tag, seen, "accept"),
        ("MAC + ID: repeated", "驗 MAC 並查編號，原樣重送", key, message, tag, seen, "duplicate"),
        ("new payment", "同額新交易，編號及標籤皆更新", key, new, new_tag, seen, "accept"),
        ("empty ID log", "清空編號紀錄後重送原交易", key, message, tag, set(), "accept"),
    ]
    for case, label, k, msg, t, cache, expected in cases:
        result = receive(variant, k, msg, t, cache)
        if verbose:
            print(f"{variant:12} {case:22} {result:10} {'PASS' if result == expected else 'FAIL'}")
        yield [variant, label, expected, result, result == expected]
