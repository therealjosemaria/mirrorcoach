# Verified Pi ↔ Mac ↔ university access

Read-only audit2026-11-03UTC. No credentials, keys, VPN/ACL settings, routes, Remote Login or account permissions were changed. No new inference request was sent.

| Path | Result |
|---|---|
| Mac→Pi `jmos0905@100.64.230.61` | SSH succeeded; export/hash/read commands completed |
| Pi→Mac `josemosciaro@100.100.101.1` | Existing public-key SSH succeeded; returned `MacBook-Pro-75.local`, user `josemosciaro` |
| Mac→university `10.167.60.148:8000` | TCP reachable; HEAD `/v1/chat/completions` returned405 |
| Pi→university directly | TCP timeout; HEAD failed; route uses `eth0`/normal router |

Pi Tailscale state is Running/Online;100.64.230.61 and Mac peer100.100.101.1 are online. No AuthURL/login request is pending. `RouteAll=false`, no exit node selected, Tailscale SSH enabled. Mac peer display/DNS label `MacBook Pro (168)` differs from actual SSH hostname; trust verified identity, not the cosmetic label. Mac's current Tailscale network service is connected. Its CLI previously reported “Failed to load preferences” despite working normal traffic.

Mac Cisco Secure Client5.1.20.333 state reports Connected to `vpn.sydney.edu.au`. Route10.0.0.0/8 usesutun9; university HEAD405 proves network/service reachability, not authenticated inference/quota. The audited Mac process does not contain `ELEC5620_API_KEY`. Do not assume SSH inherits the original authorized gateway's environment.

Pi has `wg0` UP at10.8.0.1/24, plusnmcli/wg; no openconnect/openvpn/CiscoCLI/globalprotect/forticlient executable was found. This does not establish thatwg0 is a university VPN client. The actual university route bypasseswg0. Reading WireGuard peer AllowedIPs/handshakes returned Operation not permitted; no sudo/elevated interface inspection or config change was attempted. Do not hijack this existing WireGuard configuration.

## Reverse SSH identity and supported command

Initial strict reverse check stopped because the Mac host key was unknown. Pi `ssh-keyscan` then returned an ED25519 key matching the Mac's existing `/etc/ssh/ssh_host_ed25519_key.pub` exactly. Only after independent matching was the public pin written to the task-specific known-host file. No private key was read/copied. Existing Pi `/home/jmos0905/.ssh/id_ed25519`, mode0600, authenticated successfully; its public fingerprint is `SHA256:nZsBjwcuCkJedJeTVbZLZ3ojnve1QjkXMjQc/iqDZbI`. Never put that private file in Git.

From Pi:

```sh
PI_ROOT=/home/jmos0905/meta_pt_migrations/2026-11-01T145729Z/workspace/meta_pt
ssh -o BatchMode=yes -o ConnectTimeout=6 -o ConnectionAttempts=1 \
  -o StrictHostKeyChecking=yes \
  -o UserKnownHostsFile="$PI_ROOT/runs/portable-pipeline-handoff-2026-11-03/mac-known-hosts.verified-public" \
  josemosciaro@100.100.101.1 'hostname; id -un'
```

`connections/mac-known-hosts.verified-public` contains the same public pin. On a restored authorized Pi, use that copy only after confirming the Mac/address is still the same identity. Never blindly trust keyscan, disable host checking or automatically replace a changed pin.

Mac→Pi read check: `ssh -o ConnectTimeout=12 jmos0905@100.64.230.61 'hostname; id -un'`. SCP uses the same authenticated routes and strict-host options. Transfer only checked bundles/manifests into a specified writable delivery folder; no originals/credentials or active-run overwrites. Existing Mac delivery: `/Users/josemosciaro/Documents/Codex/2026-11-02/task/acquisition-100/`; training workspace: `/Users/josemosciaro/Documents/Codex/2026-11-01/task-3/`.

## Pi agent access to the university

The supported existing architecture is Pi preparation plus an SSH-invoked Mac gateway: Pi sends only approved training transcript text/IDs/times, Mac performs university request in its authorized environment, then returns cached text results. This is remote command execution through the Mac's university VPN, **not a university VPN connection on Pi**. No IP forwarding, Tailscale subnet advertisement or exit node is needed for that architecture. Read-only remote HEAD checks need no API key; inference still requires the securely provisioned existing Mac gateway environment. Do not extract or persist the key to make a new SSH shell work. If gateway authentication is unavailable, consume cached responses and report the specific secure login/environment handoff needed.

Direct Pi university VPN connectivity is not established. No current login challenge was produced because no direct university client login was initiated. Installing/configuring a university-supported ARM64 client, credentials/MFA/profile or routes would be a new action needing a concrete supported plan and action-time approval. Do not install a guessed client or enable shared routing silently.

If direct Pi TCP access through Mac is explicitly chosen later, a narrowly scoped alternative to approve would be a temporary SSH local forward: bind **Pi127.0.0.1:18000 only**, destination **10.167.60.148:8000 through the existing Mac SSH session**, no persistent config or public listener. It was not created/tested here; it would not itself solve API authentication and must not entail copying the university key onto Pi. No broader VPN subnet route/exit-node change is proposed.

## Availability and recovery

Both devices must be awake/powered/networked, Tailscale sessions/ACLs valid, Mac SSH22 reachable, existing user allowed and Pi key still authorized. Reverse SSH does not prove training/GitHub/university authentication readiness or availability during sleep. A future Pi agent needs permission to use the existing key, not its secret contents in context.

- Timeout: check awake/network/peer state. Inspect uncertain processes before relaunch; loss of Mac control does not prove Pi work stopped.
- Tailscale or Cisco login request: forward the secure normal user handoff through parent. Do not bypass it or save credentials in chat/Git.
- Unknown/changed host key: stop and independently verify identity before updating a public pin.
- SSH Permission denied: stop; no password guessing, key copying, new keys or authorized_keys edits without specific approval.
- Replacement Mac needs Remote Login/key authorization: this is new persistent access setup, requiring specific approval; none was needed here.
- University route/API auth lost: preserve pending requests and caches; no fake/automatic alternate provider or full-media upload fallback.

`connections/reverse-ssh-verification.json` records actual checks. Tailscale and Cisco being installed on Mac does not install or authenticate either on Pi; keep these states separate.
