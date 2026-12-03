# Integrator notes

What I hit while building a lending app with Shinzo as the only reader of Ethereum mainnet (no RPC fallback), 6 Nov to 3 Dec
2026. Each entry: what happened, what I did about it, what would have saved the time. Dates are when it happened to me.
Everything here is reproducible against the public testnet; the client code that encodes the workarounds is mine.

## 1. Finding a host

**6 Nov.** There is no fixed GraphQL URL. Hosts have to be discovered from the ShinzoHub registry
(`testnet.shinzo.network:1317/shinzonetwork/host/v1/hosts`), and at any moment most entries don't answer
(on 11 Nov: 36 listed, 9 answered; on 3 Dec: 41 listed, 12 answered).
*Did:* a discovery step that probes every host, keeps the ones that answer, and records which registry id served each read.
*Would help:* a liveness/head field in the registry, or a check before listing; prune placeholder entries.

**27 Nov.** The registry REST is plain http on :1317. Production code refuses it (a forged "registered" is possible in transit).
*Did:* read the registration app over https instead.
*Would help:* https on the registry endpoint.

## 2. Query semantics (each cost an hour or two the first time)

**6 Nov.** Addresses are stored EIP-55 checksummed. An `_eq` filter with a lowercase address matches nothing, silently.
*Did:* `_ilike` everywhere.
*Would help:* one line in the docs, or case-insensitive address fields.

**6 Nov.** Range filters accept `_gt` / `_lt` only; `_ge` / `_le` are rejected.
*Did:* rewrote the ranges with off-by-one bounds.
*Would help:* accept both, or say so in the docs.

**6 Nov.** Pages cap at 2,000 documents; unbounded scans fail with "upstream unavailable".
*Did:* every scan is bounded by block range and paginated with `offset`.
*Would help:* document the cap and return a clear error for unbounded queries.

**6 Nov.** Shinzo serves history (blocks, transactions, logs, signatures), not state. There is no way to ask for a balance.
*Did:* balances come from Alchemy through one narrow function; never used as evidence.
*Would help:* say in the docs that state queries are out of scope, or whether they are planned.

## 3. Retention and completeness

**6–22 Nov.** Public hosts keep about 1,000 blocks (~3.3 h). A lender needs roughly 15 days of look-back.
Shinzo's written answer (22 Nov): 1,000 blocks by default, no network-wide retention guarantee.
*Did:* decided to run my own Host. Evidence is saved at decision time; a report states the window both hosts held.
*Would help:* a stated retention promise per host, even "best effort N blocks", visible in the registry.

**14 Nov.** A lagging host answers an empty list, HTTP 200, for blocks it doesn't hold. Same shape as "no activity".
(Verified again 3 Dec: asking a fresh host for block 20,000,000 returns `{"data":{"Ethereum__Mainnet__Block":[]}}`.)
*Did:* every read goes to two hosts that both hold the range; an empty answer counts as "no activity" only from a host that
holds the whole range, otherwise the evidence is marked "unavailable".
*Would help:* an error, or the served range in the response, for blocks outside it.

**22 Nov.** There is no way to prove a query returned every matching record; completeness is per block only
(Shinzo: zero-knowledge proofs are on the roadmap).
*Did:* a safety margin and stall/skip records in the mirror; counted only at 96 blocks deep.
*Would help:* a per-query completeness statement, even a count of documents the host holds for the range.

## 4. Signatures and registration

**6 Nov.** Each block carries 4–5 `BlockSignature` records (ES256K) from distinct generators; values can be rebuilt and compared
with what was signed. Checked 3,282 real records on 15 Nov: all matched. Good.

**14–26 Nov.** Which signers are *registered* was not discoverable. The 14 Nov registry read listed none of the 8 observed signer
keys. Shinzo's answer (22 Nov): a signer maps to a Generator through its `/registration` endpoint. Reading the open-source code
(26 Nov): the registry names Generators by a `did:key` of the node key, so signers can be matched by decoding the DID.
Shinzo confirmed (26 Nov): DID matching is correct; a migration rotated Generator keys, which explains the 4 older unmatched
signers; registered DIDs are at registration.shinzo.network.
*Did:* match by did:key; count a block only when at least 3 registered signers agree. 28 Nov sample: every current block signed
by the same 4 registered identities on both hosts. Margin over the minimum of 3 is one signer.
*Would help:* document `/registration` and the did:key relation (Shinzo opened docs issue #585 for this on 26 Nov, after the
question above; I have the working decode and can send the PR); list current keys only. The documented route is `/shinzonetwork/indexer/v1/indexers` (39 entries, 29 registered with DIDs on 3 Dec).

## 5. Outages and reliability

**26 Nov.** Public hosts were down for hours. With ~1,000 blocks of retention, an outage longer than the window leaves a
permanent hole: the mirror can never fetch those blocks from public hosts.
*Did:* an admin-only, logged "skip this range" action, allowed only when the code proves the hosts no longer hold the range;
the gap is shown in every report. Every call is logged (`shinzo_call`: success, latency, lag, host by registry id) and shared.
*Would help:* a status page; an announced retention floor; a way to backfill a range from any host that still holds it.

**28 Nov.** About 2 of every 7 two-host reads failed (one host of the pair timing out or lagging).
*Did:* retries across the live host set; the report records which host served each record.

## 6. Running an own Host (25–27 Nov, Mac M1, this release)

- Every block arrived whole, ~5.2 MB, even with a contract filter configured: ~560 GB for 15 days.
- Memory grew without limit as the fetch queue grew: 0.3 GB to 10.2 GB in under two hours.
- Settled about 45 minutes behind the chain; held 409 of 3,651 blocks, 131 of them with 3 or more signers; all five Generators delivered, unevenly.
- Sleep over ~3 h leaves a permanent hole (retention again).
*Did:* no Mac Host; a cloud Host (~$109/month) waits on cost approval. Asked Shinzo (27 Nov, Telegram) whether the Host contract filter is meant to cut storage, and for https on the registry.
Shinzo's docs PR #586 (merged 27 Nov) now documents Generator retention, pruning health and memory growth at startup.
*Would help:* a working storage filter, bounded memory, and a per-block storage figure in the hosts docs.

## Still open (asked, no answer yet)

Price and data licence; production rate limits; whether longer history or state queries are planned; completeness proofs
(roadmap); a retention promise; https on the registry; whether the Host contract filter is meant to cut storage.

## What I'd fix first, if it were my week

1. Registry: liveness + head field, prune placeholders, https. One day of work, removes the most common first-hour failure.
2. Hosts: error or range for out-of-window blocks. Small change, stops silent staleness.
3. Docs: `_ilike`, `_gt/_lt`, the 2,000 cap, no state, retention, `/registration` and did:key. One page.
