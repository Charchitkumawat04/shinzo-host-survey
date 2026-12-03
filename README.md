# shinzo-host-survey

A read-only survey of every host registered on the Shinzo testnet: is it reachable, how far behind the Ethereum head is it,
how many signatures does each block carry, and how many of those signers are registered Generators run by distinct operators.

Built while integrating Shinzo as the only reader for a lending application. Shared so the next integrator can check the
discovery layer in a minute instead of a week. Public endpoints only; no credentials; nothing is written anywhere.

## Run

```
python3 host_survey.py                      # prints the table
python3 host_survey.py --json results/today.json
```

Python 3.10+, standard library only.

## What it does

1. Reads the host registry: `http://testnet.shinzo.network:1317/shinzonetwork/host/v1/hosts`.
2. Reads the Generator registry: `https://registration.shinzo.network/api/shinzohub/generators` (the chain REST routes
   `/shinzohub/generators*` answer "Not Implemented", so the website API is used).
3. Reads the Ethereum head from a public RPC.
4. Asks each host's GraphQL for its latest 200 `Ethereum__Mainnet__BlockSignature` rows and derives: newest block, blocks behind
   the head, signatures per block, distinct signers, how many signers are registered Generators (matched by decoding the
   registry's `did:key` to the secp256k1 public key, which is the `signatureIdentity`), and distinct operator addresses.

## Results · 2026-12-03T17:37:31Z · Ethereum head 26,551,153

41 registered hosts: **12 answer, 29 unreachable.** 10 are within an hour of the head, and all 10 of those carry
signatures from at least 3 registered Generators of 3 distinct operators. 2 answer normally but serve data more than a day old, with no error.

| host | blocks behind | sigs/block | signers | registered | operators | ms |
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

Unreachable:

| host | status |
|---|---|
| http://34.66.172.230/api/v0/graphql | error: URLError |
| https://fat-upgrades-motor-speakers.trycloudflare.com/api/v0/graphql | error: URLError |
| http://167.86.76.130:8080/api/v0/graphql | error: URLError |
| http://34.63.186.249/api/v0/graphql | error: URLError |
| http://104.197.95.122/api/v0/graphql | error: URLError |
| http://20.244.46.146:8080/api/v0/graphql | error: HTTPError |
| http://152.53.209.74:9181/api/v0/graphql | error: URLError |
| http://169.58.80.27:9181/api/v0/graphql | error: URLError |
| http://149.50.110.9:8080/api/v0/graphql | error: URLError |
| http://104.197.95.122:9181/api/v0/graphql | error: URLError |
| http://34.63.186.249:9181/api/v0/graphql | error: URLError |
| http://136.112.224.56:9182/api/v0/graphql | error: URLError |
| https://ibc-test-host2.example/graphql | error: URLError |
| https://constraint-mills-price-tried.trycloudflare.com/api/v0/graphql | error: URLError |
| http://149.50.105.169/api/v0/graphql | error: URLError |
| https://e2e-host-v2.example/graphql | error: URLError |
| http://168.119.73.186:8080/api/v0/graphql | error: HTTPError |
| http://157.90.179.171:9281/api/v0/graphql | error: URLError |
| http://185.100.10.189:9281/api/v0/graphql | error: URLError |
| http://89.106.4.7:8080/api/v0/graphql | error: HTTPError |
| http://173.234.17.143:9181/api/v0/graphql | error: URLError |
| https://solving-zus-down-lucia.trycloudflare.com/api/v0/graphql | error: URLError |
| http://85.10.210.92:8080/api/v0/graphql | error: HTTPError |
| http://173.234.17.143:9181/api/v0/graphql | error: URLError |
| http://93.159.134.155:8090/api/v0/graphql | error: TimeoutError |
| https://a.shinzo.test.rocklogic.at/api/v0/graphql | error: URLError |
| http://167.86.76.130:8080/api/v0/graphql | error: URLError |
| https://regtest.example/graphql | error: URLError |
| https://toll-head-kenny-publication.trycloudflare.com/api/v0/graphql | error: URLError |

## What this means for an integrator

- On the hosts at the head, the "signed by independent, registered operators" property holds today: 4 signatures per block from
  4 registered Generators and 4 operators.
- A client that picks a host from the registry gets a dead endpoint 29/41 times and a silently stale one
  2/12 times. Nothing in the response says "stale"; `blockNumber` simply stops advancing.
- Two changes would remove most of the risk: a liveness or head field in the host registry (or a check before listing), and hosts
  answering an error, or stating their range, for blocks they do not hold.

## Limits

- One sample per host per run. Re-run before quoting; hosts come and go.
- "Registered" means the signer's key appears in the Generator registry with `registered: true`. Keys rotated before registration
  show as unregistered.
- The Ethereum head comes from one public RPC; a few blocks of jitter are expected.

MIT licence.
