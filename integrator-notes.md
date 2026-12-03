# Feedback to the Shinzo team, from building on Shinzo

The report below was written on 26 November 2026 from our own reads and runs, each with how to reproduce it. Three of its
questions have moved since; this note says where things stand on 3 December, so you can skip what is already settled.

## Update since 26 November

- **Who may sign (3.2, question 1): answered.** Shinzo's reply of 26 Nov: a block signer is matched to a registered Generator by
  `did:key` derived from the same node identity key as `signatureIdentity`; registered DIDs are published at
  registration.shinzo.network; four of the eight keys we had observed predate a key rotation. On 28 Nov the registry listed
  28 registered identities for chain 1, including all eight; every sampled block was signed by the same four registered
  identities on both hosts, one above our minimum of three. On 3 Dec, on every host at the chain head (10 of 41), all four
  signers per block were registered Generators from four distinct operators. The documented route is
  `/shinzonetwork/indexer/v1/indexers`; the same list is served over https by the registration app. What remains from 3.2:
  the chain REST is plain http (our production refuses it), and the matching rule is still undocumented (Shinzo's docs
  issue on Generator identity verification is the right place; we can send the section).
- **Retention and completeness (2, question 5): partly answered.** Shinzo's written answers of 22 Nov: hosts keep 1,000 blocks
  by default with no network-wide guarantee; completeness is verifiable per block only, zero-knowledge proofs are on the
  roadmap; Shinzo's own mainnet is targeted for Q4 2027. We decided the same day to run our own Host. A per-host retention
  figure and a per-host "complete for this block" signal are still the asks.
- **Host freshness, added 3 Dec.** A survey of all 41 registered hosts (script and raw results in this repository's README):
  12 answered, 29 did not (7 of them plainly test entries); 10 of the 12 were at the head; 2 answered normally while 13 and
  16 days behind, with no error and no range in the response. A liveness or head field in the registry would remove the
  most common first-hour failure for a new integrator.
- **Generator retention and pruning (5.3): partly answered** by Shinzo's docs change of 27 Nov on retention, pruning health and
  memory growth at startup.

Everything else in the report, in particular the two documents per log (4), the private Host falling behind with unbounded
memory (5.1, 5.4), and the event filter not bounding storage (6.3), stands as written and is unanswered.

---

Every point below comes from our own reads or runs, each with how to reproduce it. No key, secret, private address or
host address appears: hosts and Generators are not named, and signer keys are counted, never written. Dates and times are
UTC. We can share the recorded responses, the run samples and the analysis script on request.

**Who we are and how we use Shinzo.** An independent inspector for SME loans in Singapore. Shinzo is our only reader of
Ethereum mainnet. For each on-chain fact a report relies on, we:
- read it from two public hosts;
- recompute every BlockSignature's Merkle root from its CIDs, and verify every ES256K signature ourselves;
- rebuild the log's values from its DefraDB commit;
- require at least 3 distinct signers holding each document.

We have been reading since 6 Nov 2026, and ran a private Host of our own on 25 Nov.

## 1. Summary: what would help us most

1. **A documented answer to "who may sign a BlockSignature"** (3.2 and 3.3).
   - The keys that sign blocks are not in the indexer registry.
   - The Generator registry endpoint answers "not implemented".
   - `/registration` is undocumented.
2. **Completeness and retention guarantees, or at least published figures, per host** (2).
3. **Why every log is served as two documents signed by disjoint groups of Generators,** and which one a reader should
   rely on (4).
4. **A private Host that keeps up with the tip, and a bounded queue.** Ours fell behind, and its memory grew until we
   stopped it (5.1 and 5.4).
5. **Event filters that bound storage.** A single-contract allowlist stored other contracts' logs and transactions for
   every new block (6.3).
6. **Docs that match the shipped client:** the keyring setting, the pruning keys and the filter's OR semantics (5.2,
   5.3 and 6.1).

## 2. Reliability of the public hosts, from our reads

**Our survey of 12 Nov 2026, 13:59 UTC:**
- 36 hosts were listed in the testnet host registry. 9 answered with Ethereum mainnet data; 27 did not answer or
  returned errors.
- 7 of the 9 were at the chain head. One was about 470 blocks behind (about 1.5 hours), and one about 10,500 behind
  (about 1.5 days).
- History kept: about 1,000 blocks on most hosts (about 3.3 hours); one kept about 15,000, one about 114,000 and one
  about 612,000.
- No retention guarantee is published. A reader needing a block older than about 3 hours depends on one of a few
  long-history hosts.

**A host can serve signed data and still be incomplete** (our recorded responses of 14 Nov 2026). On block 26,407,015
one host served 225 logs (450 documents) and another served only 36 logs, all among the first host's. Nothing in the
second host's answer said it was partial.
- Reproduce: query `Ethereum__Mainnet__Log(filter: {blockNumber: {_eq: 26407015}})` on two hosts that hold the block,
  and compare the counts.
- The signed CID list (`cidCount` and `cids`) lets a careful reader detect the gap. A host-side "complete for this
  block" flag or count would help every reader.

**Query behaviour that surprised us** (6 and 13 Nov 2026):
- Range filters take `_gt` and `_lt` only (`_ge` and `_le` are refused).
- Pages cap at 2,000 documents, and unbounded scans answer "upstream unavailable".
- Without an `order`, offset pages have no promised order. An `order` object naming two fields is refused ("each order
  argument can only define one field"); a list of one-field objects works.
- Addresses are stored EIP-55 checksummed, so equality needs `_ilike`.
- Documenting these would save every integrator the same discovery.

## 3. The signed format and who signs

**3.1 The format, worked out by recomputation, not from docs** (our recomputation of 13 Nov 2026 on block 26,406,644).
- The signed CIDs are each document's head commit CID.
- The Merkle tree: leaves are sha256 of the CID's 36 bytes, sorted by those bytes; an odd node is paired with itself.
- The signature: ES256K over sha256 of the root's 32 bytes, as DER hex.
- 24 combinations were tried before this one matched.
- Ask: publish this recipe, with a test vector, so readers can verify without reverse-engineering.

**3.2 The signers are not in the registry a reader can see** (13 Nov 2026).
- None of the four signers of block 26,406,644 is in `/shinzonetwork/indexer/v1/indexers` (34 entries, 24 marked
  registered), either by `validator_pubkey` or by the address derived from the key.
- Only one registered entry there carries an ES256K key at all.
- `/shinzonetwork/generator/v1/generators` answers "not implemented".
- Reproduce: list the signers of any recent block's BlockSignatures, and search both endpoints for them.
- Effect: a strict reader cannot tie a signature to a registered party, so our reports label Shinzo data "signed by
  observed keys" instead of "signed by registered indexers".

**3.3 `/registration` is undocumented** (25 Nov 2026).
- We built a strict check of a Generator's `/registration` answer against a recorded Generator Registry snapshot
  (precompile `0x0212`), against an assumed schema.
- Ask:
  - the response's fields;
  - whether it is signed by the node identity key;
  - how a reader checks it against the registry.

## 4. Every log, two documents, two disjoint groups of signers

- **Found** in our recorded responses of 14 Nov 2026, blocks 26,407,015 and 26,413,000. **Every** log on both blocks
  (699 on 26,413,000 and 225 on 26,407,015) is held as two Log documents.
- **They differ only in their identities and links.** Both documents serve identical values, but they have different
  `_docID`s and version CIDs. Their relation links (`_blockID`, `_transactionID`) differ too.
- **Their signers never overlap.** Each block has 8 signatures by 8 keys. For every duplicated log on both blocks, each
  of its two documents is held by 4 keys, and the two groups of 4 are disjoint: no key signs both documents.
- **Block 26,406,644 (13 Nov) had no duplicates:** 4 signatures, one document per log.
- **Reproduce:** for a log, collect its documents' `_version[0].cid`; for each, list the BlockSignatures whose `cids`
  contain it; compare the signer sets.
- **Question:** is this by design (two Generator groups each writing their own documents, a sharding scheme), or
  duplication? If by design, which document is canonical, and should a reader require signers on each document or on
  either?
- **Our reading:** each document must be held by at least 3 signers.

## 5. Running our own Host (private, outbound-only), 25 Nov 2026

**Set-up:**
- the published `shinzo-host-client` Ethereum mainnet image, pinned by digest, on linux/amd64 (emulated on Apple
  Silicon);
- 12 GB of memory (`GOMEMLIMIT=11GiB`) and 6 cores;
- air-gapped (`hub_base_url: ""`) and unregistered;
- libp2p dialling out only; started at the tip, with pruning off;
- the four Generators given in `chains[].generators` and as bootstrap peers.

We made three runs: **a run without a filter** (15:10 to 17:01), **a first filtered run** (a contract plus a topic,
17:02 to 17:07), and **a second filtered run** (one contract, no topic, from 17:08).

**5.1 The Host falls behind, and its own queue is the bottleneck** (the run without a filter).
- **Lag** (the age of the newest block held): 27 minutes at 15:52, then 43 to 47 minutes from 16:22 to 17:01. From
  15:40 to 16:25 its newest block advanced 120 blocks, against the chain's 225 or so: about half the chain's pace.
- **Fetches**, from the Host's own `CAR fetch outcomes` and `p2p stats` lines, one 30-second window sampled each minute
  (69 windows, 15:52 to 17:01):
  - from each document's creating Generator: 140,045 fetched, 33,780 requests failed, and 2,382 retries failed;
  - 98,641 not attempted because the Host's queue was full (`creatorQueueFull`);
  - from other peers: 25,558 fetched, 14,300 requests failed, and 53,229 not attempted because the queue was full
    (`relayQueueFull`);
  - 647 documents dropped in all, at most 89 in one window, out of 348,881 merged.
- So most fetches succeed, and the queue being full is the larger loss: 151,870 fetches not attempted, against 50,462
  that failed.
- **Errors in the log:** `syncDAG failed ... failed to load linked block during DAG sync: context deadline exceeded`,
  and `stream reset ... unexpected EOF`.
- **CPU is not the limit:** 287 CPU-seconds in the first 30 minutes on 6 cores. Memory then was 2.75 GB.
- Ask: is a private, unregistered Host served at a lower priority? What should it configure (queue sizes, worker
  counts) to keep up?

**5.2 Bug: `DEFRA_KEYRING_SECRET` alone does not start the Host.**
- The install page says "The only required setting is the keyring secret" (`DEFRA_KEYRING_SECRET`).
- With that variable set and `defradb.keyring_secret: ""` in a mounted `config.yaml`, the Host panics:
  `failed to start hosting: error starting defra instance: failed to open keyring: keyringSecret is required`.
- The client's `config/config.go` reads `START_HEIGHT`, `BOOTSTRAP_PEERS`, `DEFRADB_P2P_*`, `DEFRA_URL` and
  `INDEXER_SCHEMA_*` from the environment, but not the keyring secret.
- Reproduce: mount a `config.yaml` with `keyring_secret: ""`, set `DEFRA_KEYRING_SECRET`, and start the image.
- Workaround: put the secret in the config file.
- **Related:** the shipped `config/config.yaml` sets `keyring_secret: "pingpong"` (line 3). A Host run from the example
  keeps a known keyring secret. Worth a warning in the file and the docs, or no default at all.

**5.3 The docs against the shipped config.** The config reference says:
- `max_blocks` defaults to 10,000 and ships at 2,000;
- `docs_per_block` exists.

The shipped `config/config.yaml` (main branch, read 25 Nov 2026) has `max_blocks: 1000` and `max_docs_per_cycle`, and
no `docs_per_block`. Shinzo's docs issue #532 also says 1,000.

**5.4 Memory grows without bound while the Host is behind** (the run without a filter).

| UTC | 15:10 | 15:40 | 15:55 | 16:10 | 16:25 | 16:40 | 16:55 | 17:01 |
|---|---|---|---|---|---|---|---|---|
| memory (GB, cgroup) | 0.26 | 2.75 | 4.49 | 5.65 | 6.50 | 7.91 | 8.81 | 10.18 |

- `queueDepth` rose with it: 10,402 at 15:52, 12,874 at 16:12, 15,757 at 16:32, 18,479 at 16:53 and 19,045 at 17:01.
- We stopped it at 10 GB, inside a 12 GB container with `GOMEMLIMIT=11GiB`. A Host that cannot keep up queues in
  memory until it is killed.
- Ask: a bound on the queue, or back-pressure, so a slow Host falls behind on disk rather than growing in memory.

**5.5 What the Host held, and its disk per block** (the run without a filter, at 17:01, read from the Host's own API).
- 409 blocks held, in a range of 3,651 (26,489,690 to 26,493,340). One hole is 3,175 blocks; there are smaller gaps
  near the tip.
- It started at the tip, yet first received a batch of blocks produced from 04:05 UTC, about 11 hours before it
  started. Ask: why?
- **Signatures:** 792 BlockSignature documents from 5 keys (G1 to G5), covering 761 key-and-block pairs. The other 31
  are a key signing a block it had already signed.
  - Blocks by distinct signers: 57 with 0, 140 with 1, 81 with 2, 65 with 3 and 66 with 4. Only 131 of 409 blocks have
    3 or more.
  - Blocks signed by each key: G1 97, G2 231, G3 121, G4 159, G5 153. All five deliver, unevenly.
- **Completeness,** on 10 sampled blocks: 8 hold exactly their signed `cidCount`; 2 are partial (910 of 1,596; 1,271
  of 1,460).
- **Disk:** 2.54 GB at the end, against 0.40 GB empty. That is about 5.2 MB per block held, unfiltered and unpruned. It
  is an upper estimate, since some blocks are partial. For 15 days (about 108,000 blocks) it is about 560 GB.
- **Filtered:** no smaller. Under a single-contract filter, new blocks filled with the logs of every contract (6.3), so a
  filtered Host needs about the same disk per block.
- Reproduce: page `Ethereum__Mainnet__Block(order: {number: ASC}, limit: 1000, offset: n)` and
  `Ethereum__Mainnet__BlockSignature(order: {blockNumber: ASC}, ...)` on the Host's own API, then count missing heights
  and signers per block.

**5.6 Traffic does not fall with a filter.**
- Without a filter, 15:10 to 17:01: 11.16 GB received and 5.12 GB sent, about 6.0 GB an hour down and 2.8 up. The peak
  minute was 2.6 MB/s (21 Mbit/s), against an average of about 14 Mbit/s.
- The second filtered run, in its first 30 minutes: 3.06 GB received and 1.85 GB sent, about 6.2 GB an hour down and
  3.8 up.
- This matches the docs: "This is what controls what gets stored". But it means a filtered Host still needs the full
  bandwidth. The Host accepts no inbound connection, so its upload goes over the connections it opens (relaying). Ask:
  can a private, read-only Host stop relaying?

**5.7 `LOG_LEVEL=debug` gives no debug output.**
- With `LOG_LEVEL=debug` in the container (checked inside it), the first 3 minutes of log held 408 lines: none at DEBUG,
  94 at INFO, and 309 warnings and errors.
- The client's `LoggerConfig` has only `development`.
- So per-peer fetch outcomes are not visible: `CAR fetch outcomes` gives totals only, with no peer. We could not tell
  load from refusal per Generator.
- Reproduce: start the image with `LOG_LEVEL=debug` and count the lines at DEBUG or DBG.

**5.8 Minor, at start:**
- `WARNING: sonic/ast only supports (go1.17~1.26 and amd64 CPU) or (go1.20~1.26 and arm64 CPU), but your environment is
  not suitable and will fallback to encoding/json`: the image is built with Go 1.27.3, so the fast JSON path is off.
- Each bootstrap peer is logged twice ("Bootstrap peer (configured)": 8 lines for 4 peers), once from `BOOTSTRAP_PEERS`
  and once from `chains[].generators`.

## 6. Event filters (from the docs, the client's source and our filtered runs)

The source is `shinzo-host-client`, `pkg/host/replication_filter.go`, main at `814c84ca6d6d`, read 25 Nov 2026.

**6.1 A group that looks like "this contract's Transfer events" means "this contract's logs, or any Transfer".**
- Line 184: "A group matches when any of its contract filters or topic filters hit."
- The shipped `config/config.yaml` example "stablecoins" (USDT and USDC, plus topic `Transfer`) reads as AND but admits
  every token's transfers.
- Our first filtered run (XSGD's contract plus topic `Transfer`) stored 1,650 logs in 2 blocks: 1,512 Transfers from
  every token, and none of XSGD's (read during that 6-minute run; not kept).
- Reproduce: the group above, then count stored logs by address.
- Ask: say OR in the docs and the example, or add an AND form ("this contract's events with this topic").

**6.2 The filter fails open while schemas resolve, and when a field has not arrived.**
- Lines 51 to 53: "a rule that needs a missing field allows the document; DefraDB asks again once it has fetched the
  values. Every document is allowed until ResolveCollections has run."
- Lines 103 and 262: "can't determine — allow".
- In the same 2 blocks, 138 stored logs matched neither rule (read during that 6-minute run; not kept).
- Ask: is a document allowed this way removed once its fields arrive and fail the rule? If not, a filtered Host's disk
  is not bounded by its filter.

**6.3 A single-contract allowlist stores other contracts' logs and transactions for every new block: the filter does not
bound disk.**
(Our second filtered run, 17:08 to 18:22 UTC.)
- **The config:** `event_filter.enabled: true`, `mode: allowlist`, `cascade_filters: true`, one group with one contract
  (XSGD's address, `types: ["log"]`) and no topics. It was checked inside the container, on a fresh volume.
- **What arrived,** sampled every 2 minutes from the Host's own API: 30 new blocks, one or two at a time. At the last
  sample they held 12,726 Log documents and 3,196 Transactions. None of the logs was XSGD's, and no XSGD log was held
  anywhere.
  - About 424 logs a block. Of the 13 blocks that first appeared after our first sample (17:38), 11 appeared with 0 logs
    and filled over the next 2 to 6 minutes to hundreds of other contracts' logs: 26,493,605 went 0, 444, 773 (17:47 to
    17:51); 26,493,613 went 0, 373, 590 (18:09 to 18:15); 26,493,615 went 0, 184, 716 (18:15 to 18:19). Of the other
    two, one arrived at the last sample, and one held no log throughout.
  - We cannot say each block is complete: that would need its signed `cidCount`, and not every block's signature had
    arrived. What the samples show is that the filter let in other contracts' logs for new blocks, not only at the
    start, until the run ended.
- **Why it ended at 18:22:** our test machine went to sleep, our side and not yours. The window was not chosen.
- The 15 back-filled blocks from about 04:05 UTC held only their Block document, with 0 logs and 0 transactions.
- **Transactions:** a log-only allowlist with no transaction contract should store no Transaction, since
  `allowTransaction` (lines 114 to 119) matches only listed contracts. Its one exception is a transaction without a `to`
  field (a contract creation), which it allows (`hasFields` fails open, as in 6.2). That is a few a block, not 3,196.
- Reproduce: the config above on a fresh volume. Then, every few minutes, page `Ethereum__Mainnet__Log` and
  `Ethereum__Mainnet__Transaction` by `blockNumber`, and count per block and by address.
- Ask: is the filter applied on this image's replication path? If documents are allowed while "fields are missing"
  (6.2), are they ever removed?

**6.4 Blocks and BlockSignatures always pass** (line 70; Blocks are checked only against `block_range`), as the docs say.
Our check depends on it. In the second filtered run the Host held 91 signatures, on 42 blocks.

**6.5 What the docs say, and do not say.**
- The guide says filters control storage, not what arrives: "This is what controls what gets stored."
- "Blocks and BlockSignatures always pass through regardless of filter settings", so a filtered Host keeps each block's
  full signed CID list.
- Filters work only on a Host serving one chain, and snapshots need a Host serving Ethereum mainnet alone (the client's
  `CheckChainSettings`).
- **Not stated:** whether signatures are still verified when filters are on.

## 7. Questions, in one list

1. Which registry lists the keys that sign BlockSignatures, and how is it read? (3.2)
2. What is `/registration`'s schema, and is it signed? (3.3)
3. Are the two documents per log by design, and which should a reader rely on? (4)
4. How does a private Host keep up, are unregistered Hosts served less, and can its queue be bounded? (5.1 and 5.4)
5. Is there a per-host completeness signal, and a retention figure, per host? (2)
6. Is the event filter applied on the replication path, and are documents allowed while fields are missing ever
   removed? (6.2 and 6.3)
7. Are signatures verified on a filtered Host? (6.5)
8. Which pruning keys and defaults are current, and should the example keep a keyring secret? (5.2 and 5.3)
