# Shinzo testnet: host survey, 3 December 2026

One script. It asks every host in the Shinzo host registry the same question and prints what came back.
Nothing is written anywhere. Public endpoints only. Standard-library Python, no install.

## If you read one thing

- 41 hosts are in the registry. 12 answer. 29 do not (7 of the 29 look like test entries: `*.example`, `*.trycloudflare.com`; a client reading the registry cannot tell them from real hosts).
- 10 of the 12 are at the chain head. Every one of them has 4 signatures per block, from 4 registered Generators, 4 different operators. Good.
- 2 of the 12 answer normally but are 13 days and 16 days behind the head. They return no error and no range. A client cannot tell.
- The chain REST route for Generators (`:1317/shinzohub/generators`) says `Not Implemented`. Only `registration.shinzo.network/api/shinzohub/generators` has the list.

## Run it (30 seconds)

```
python3 host_survey.py
```

Output is one line per host: how many blocks behind the head, signatures per block, distinct signers, how many of those signers are registered, how many distinct operators, response time.

## The four calls it makes

1. Host list: `curl http://testnet.shinzo.network:1317/shinzonetwork/host/v1/hosts?pagination.limit=500`
2. Generator list: `curl https://registration.shinzo.network/api/shinzohub/generators?page=1&limit=500`
3. Ethereum head: `eth_blockNumber` on `https://ethereum-rpc.publicnode.com`
4. Each host, same GraphQL query:

```graphql
{ Ethereum__Mainnet__BlockSignature(limit: 200, order: {blockNumber: DESC}) { blockNumber signatureIdentity } }
```

## How "registered" is decided

`signatureIdentity` on a BlockSignature is the signer's compressed secp256k1 public key (33 bytes, hex).
Each Generator in the registry has a `did:key`. Decode it: base58 → drop the 2-byte multicodec prefix `e701` → the same 33-byte key.
If the decoded key equals the `signatureIdentity`, that signer is a registered Generator, and `operatorAddress` tells you who runs it.

Example from today, host `51.178.74.112`:

| signatureIdentity (signer key) | registered | operator |
|---|---|---|
| `02f2a460d0…63602f` | yes | `shinzo1d6up0jxvj03fhxf3yklzz73g0c8sg66j92e560` |
| `035276c266…0cedbd` | yes | `shinzo13eys9kz5u6n74az2nrt0resqgy7fnns89wjca9` |
| `03b277b72d…7e9a6a` | yes | `shinzo1wje6wjmcj3hmzf5s93eneap9m4k94jglpy32mx` |
| `03da66edac…14fc10` | yes | `shinzo1p2a4a358uan8xprrmf8h0g86njkhe5gm8y3h25` |

## All 12 hosts that answered

Ethereum head at the time: 26,551,153 (block times ≈ 12 s, so 7,200 blocks ≈ 1 day).
"sigs per block" is counted on the host's newest block, which may still be collecting signatures; "distinct signers" and "registered" are counted over the latest 200 rows. A negative "blocks behind" means the host was a block ahead of the public RPC used for the head.

| host | blocks behind | sigs per block | distinct signers | registered | operators | ms |
|---|---:|---:|---:|---:|---:|---:|
| https://host02.infra.shinzo.network:8443/api/v0/graphql | -1 | 3 | 4 | 4 | 4 | 5684 |
| http://149.50.96.211:9181/api/v0/graphql | -1 | 3 | 4 | 4 | 4 | 3336 |
| https://shinzo.conqueror.dev/api/v0/graphql | 0 | 4 | 4 | 4 | 4 | 7519 |
| http://51.178.74.112:9181/api/v0/graphql | 0 | 4 | 4 | 4 | 4 | 651 |
| https://shinzo-host.pathrocknetwork.org/api/v0/graphql | 0 | 4 | 4 | 4 | 4 | 1433 |
| https://host03.infra.shinzo.network:8443/api/v0/graphql | 0 | 4 | 4 | 4 | 4 | 2757 |
| https://host01.infra.shinzo.network:8443/api/v0/graphql | 0 | 4 | 4 | 4 | 4 | 7514 |
| https://shinzo-testnet-host01.natsai.xyz/api/v0/graphql | 1 | 4 | 4 | 4 | 4 | 990 |
| http://173.212.222.6:19181/api/v0/graphql | 1 | 4 | 4 | 4 | 4 | 3057 |
| http://54.39.131.67:9181/api/v0/graphql | 32 | 2 | 4 | 4 | 4 | 2920 |
| https://shinzo-host.stakeme.pro/api/v0/graphql | 95,775 | 1 | 1 | 0 | 0 | 3379 |
| http://144.91.80.150:443/api/v0/graphql | 114,211 | 1 | 4 | 4 | 4 | 1768 |

Reading the two stale rows:
- `https://shinzo-host.stakeme.pro/api/v0/graphql`: newest block 26,455,378, 13 days old. 1 signature per block. 1 distinct signer, 0 registered. The response looks like any healthy host's.
- `http://144.91.80.150:443/api/v0/graphql`: newest block 26,436,942, 16 days old. 1 signature per block. 4 distinct signers, 4 registered. The response looks like any healthy host's.

## The 29 that did not answer

`URLError` = connection refused, DNS failure or no answer within 12 s. `HTTPError` = answered with a non-200 status. `TimeoutError` = no answer within 12 s.

| host | what happened |
|---|---|
| http://34.66.172.230/api/v0/graphql | URLError |
| https://fat-upgrades-motor-speakers.trycloudflare.com/api/v0/graphql | URLError, looks like a test entry |
| http://167.86.76.130:8080/api/v0/graphql | URLError |
| http://34.63.186.249/api/v0/graphql | URLError |
| http://104.197.95.122/api/v0/graphql | URLError |
| http://20.244.46.146:8080/api/v0/graphql | HTTPError |
| http://152.53.209.74:9181/api/v0/graphql | URLError |
| http://169.58.80.27:9181/api/v0/graphql | URLError |
| http://149.50.110.9:8080/api/v0/graphql | URLError |
| http://104.197.95.122:9181/api/v0/graphql | URLError |
| http://34.63.186.249:9181/api/v0/graphql | URLError |
| http://136.112.224.56:9182/api/v0/graphql | URLError |
| https://ibc-test-host2.example/graphql | URLError, looks like a test entry |
| https://constraint-mills-price-tried.trycloudflare.com/api/v0/graphql | URLError, looks like a test entry |
| http://149.50.105.169/api/v0/graphql | URLError |
| https://e2e-host-v2.example/graphql | URLError, looks like a test entry |
| http://168.119.73.186:8080/api/v0/graphql | HTTPError |
| http://157.90.179.171:9281/api/v0/graphql | URLError |
| http://185.100.10.189:9281/api/v0/graphql | URLError |
| http://89.106.4.7:8080/api/v0/graphql | HTTPError |
| http://173.234.17.143:9181/api/v0/graphql | URLError |
| https://solving-zus-down-lucia.trycloudflare.com/api/v0/graphql | URLError, looks like a test entry |
| http://85.10.210.92:8080/api/v0/graphql | HTTPError |
| http://173.234.17.143:9181/api/v0/graphql | URLError |
| http://93.159.134.155:8090/api/v0/graphql | TimeoutError |
| https://a.shinzo.test.rocklogic.at/api/v0/graphql | URLError |
| http://167.86.76.130:8080/api/v0/graphql | URLError |
| https://regtest.example/graphql | URLError, looks like a test entry |
| https://toll-head-kenny-publication.trycloudflare.com/api/v0/graphql | URLError, looks like a test entry |

7 of these look like test entries (`*.example` domains, `*.trycloudflare.com` tunnels). The registry still serves them to clients as if they were hosts; a client has no field to filter them out.

## Why this matters for anyone reading through the registry

Pick a host at random from the registry: 29 in 41 does not answer (including 7 apparent test entries the client cannot distinguish). Of the ones that answer, 2 in 12 is weeks old and does not say so.
A client that trusts the registry and checks signatures still ends up with stale data, because the signatures are valid, just old.

## What would fix it

1. Registry: a liveness check before listing, and a `head` (newest block) field per host. Prune placeholder entries.
2. Hosts: return an error, or state the range held, for blocks outside it. Verified today on `51.178.74.112`: asking for block 20,000,000 (far outside the ~1,000-block window) returns `{"data":{"Ethereum__Mainnet__Block":[]}}` with HTTP 200. Same shape as "no activity".
3. Chain REST: implement `/shinzohub/generators`, or document the website API as the public route.

## Limits of this survey

- One sample per host at one moment. Re-run before quoting.
- A signer whose key was rotated before registration shows as unregistered.
- The head comes from one public RPC; a few blocks of jitter is normal (negative "behind" means the host was ahead of that RPC).

Raw results: `results/host_survey_2026-12-03.json`. MIT licence.
