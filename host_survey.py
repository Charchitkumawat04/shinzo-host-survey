#!/usr/bin/env python3
"""Survey every registered Shinzo testnet host: reachable? how far behind the Ethereum head? how many signatures per block,
from how many distinct, registered Generators and operators? Read-only; public endpoints only; no credentials.

Usage: .venv/bin/python scripts/host_survey.py [--json out.json]
This is the seed of the completeness check: the same probe, pointed at a team's own sources, becomes the 10-minute canary.
"""
from __future__ import annotations

import base64
import concurrent.futures as cf
import json
import sys
import time
import urllib.request

REGISTRY = "http://testnet.shinzo.network:1317/shinzonetwork/host/v1/hosts?pagination.limit=500"
GENERATORS = "http://testnet.shinzo.network:1317/shinzonetwork/indexer/v1/indexers?pagination.limit=500"   # documented route
GENERATORS_WEB = "https://registration.shinzo.network/api/shinzohub/generators?page=1&limit=500"       # same list, https
ETH_RPC = "https://ethereum-rpc.publicnode.com"
QUERY = '{"query":"{ Ethereum__Mainnet__BlockSignature(limit: 200, order: {blockNumber: DESC}) { blockNumber signatureIdentity } }"}'
ALPH = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def b58d(s: str) -> bytes:
    n = 0
    for ch in s:
        n = n * 58 + ALPH.index(ch)
    b = n.to_bytes((n.bit_length() + 7) // 8, "big")
    return b"\x00" * (len(s) - len(s.lstrip("1"))) + b


def get(url: str, data: bytes | None = None, timeout: int = 15):
    headers = {"User-Agent": "ShinzoHostSurvey/1.0"}
    if data:
        headers["content-type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def main() -> int:
    hosts = get(REGISTRY)["hosts"]
    try:
        gens = get(GENERATORS)["indexers"]
    except Exception:
        gens = get(GENERATORS_WEB)["generators"]
    reg: dict[str, dict] = {}
    for g in gens:
        if str(g.get("did", "")).startswith("did:key:z"):
            reg[b58d(g["did"][9:])[2:].hex()] = g          # multicodec 0xe701 = secp256k1-pub, then the 33-byte key
        try:
            vk = g.get("validatorPublicKey") or g.get("validator_pubkey") or ""
            reg[base64.b64decode(vk).decode().lower().removeprefix("0x")] = g
        except Exception:
            pass
    head = int(get(ETH_RPC, b'{"jsonrpc":"2.0","id":1,"method":"eth_blockNumber","params":[]}')["result"], 16)

    def probe(h: dict) -> dict:
        url, t0 = h["endpoint_address"], time.time()
        try:
            rows = get(url, QUERY.encode(), timeout=12)["data"]["Ethereum__Mainnet__BlockSignature"]
            if not rows:
                return {"host": url, "status": "empty"}
            newest = max(x["blockNumber"] for x in rows)
            signers = {x["signatureIdentity"] for x in rows}
            regd = {s for s in signers if s in reg}
            return {"host": url, "status": "ok", "newest": newest, "behind": head - newest,
                    "sigs_per_block": sum(1 for x in rows if x["blockNumber"] == newest), "signers": len(signers),
                    "registered_signers": len(regd), "operators": len({reg[s].get("operatorAddress") or reg[s].get("operator_address") for s in regd}),
                    "ms": int((time.time() - t0) * 1000), "signer_ids": sorted(signers)}
        except Exception as e:
            return {"host": url, "status": f"error: {type(e).__name__}"}

    with cf.ThreadPoolExecutor(16) as ex:
        res = list(ex.map(probe, hosts))
    ok = [r for r in res if r["status"] == "ok"]
    fresh = [r for r in ok if r["behind"] <= 300]
    out = {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "head": head, "registered_hosts": len(hosts),
           "generators": {"entries": len(gens), "registered": sum(1 for g in gens if g.get("registered"))},
           "answered": len(ok), "unreachable": len(res) - len(ok), "fresh_1h": len(fresh),
           "fresh_with_quorum3": sum(1 for r in fresh if r["registered_signers"] >= 3 and r["operators"] >= 3),
           "stale_over_1d": sum(1 for r in ok if r["behind"] > 7200), "hosts": res}
    if "--json" in sys.argv:
        with open(sys.argv[sys.argv.index("--json") + 1], "w") as f:
            json.dump(out, f, indent=1)
    print(f"{out['at']} · head {head} · hosts {len(hosts)}: {len(ok)} answer, {out['unreachable']} unreachable · "
          f"fresh ≤1h {len(fresh)} (with ≥3 registered signers/operators: {out['fresh_with_quorum3']}) · stale >1d {out['stale_over_1d']}")
    print(f"{'host':50} {'behind':>8} {'sig/blk':>7} {'signers':>7} {'reg':>4} {'ops':>4} {'ms':>6}")
    for r in sorted(ok, key=lambda r: r["behind"]):
        print(f"{r['host'][:50]:50} {r['behind']:>8} {r['sigs_per_block']:>7} {r['signers']:>7} {r['registered_signers']:>4} {r['operators']:>4} {r['ms']:>6}")
    for r in res:
        if r["status"] != "ok":
            print(f"{r['host'][:50]:50} {r['status']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
