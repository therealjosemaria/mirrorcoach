# Current Pi, Mac and university connection guide

Verified state after the separately authorized network follow-through on
3 November 2026. This guide supersedes the earlier read-only connection snapshot
for current operational state. The original snapshot and public host pin remain
unchanged in `archives/2026-11-03/pi-audit/`.

## What works and what remains unresolved

| Route | Verified outcome |
| --- | --- |
| Mac to Pi | Existing Tailscale/SSH works |
| Pi to Mac | Existing public-key SSH works with independently verified host pin |
| Mac to university endpoint | TCP works; HTTP HEAD returns 405 |
| Pi-initiated command through Mac to university | HTTP HEAD returns 405 |
| Direct Pi university VPN and Qwen | Not authenticated; direct pipeline unresolved |

HTTP 405 establishes transport/service reachability, not API authentication,
model inference, quota or useful throughput. No successful authenticated Qwen
request was performed in these network trials. A Mac SSH shell did not inherit the
original gateway API key. Use only an already authorized, securely provisioned
Mac gateway or existing cached teacher outputs; do not copy credentials to Pi.

## Completed direct-Pi attempts

OpenConnect 9.12 was installed from the official Debian source under separate
user authorization. Two foreground terminal authentication attempts repeatedly
returned the `cloud_idp` username/password form and did not complete authentication
or MFA. The second client stopped at 03:26:56 UTC. Those results do not prove the
password was wrong; do not ask for more password guesses.

At 03:37:28 UTC, one authorized credential-free probe used authentication-only
mode, the observed group, external-browser support, `--no-passwd` and noninteractive
operation. The client supports the option, but the gateway did not invoke its
browser handler and returned authentication failure (exit 1). No username/password,
login URL, cookie or raw authentication output was submitted or retained by that
probe. No browser login or authenticated Qwen request occurred.

The existing Pi graphical session and browsers were present, but no running
remote-desktop service/listener was found. Existing SSH refused untrusted X11
forwarding. Mac XQuartz was started for that check, without preference/security
changes. No alternative forwarding mode, remote-access service or persistent
configuration was enabled after the refusal. No safe user-visible Pi browser
handoff was established.

Final checks at 03:39:06 UTC found no OpenConnect process or `usyd0` interface.
Default route, DNS and Tailscale route matched the pretrial baseline. No client or
tunnel remains, and **no further VPN attempts are authorized by this guide**.
OpenConnect remains installed; it was not silently removed.

## Existing reverse SSH route

From the authorized Pi, after confirming the same Mac identity:

```sh
PI_ROOT=/home/jmos0905/meta_pt_migrations/2026-11-01T145729Z/workspace/meta_pt
ssh -o BatchMode=yes -o ConnectTimeout=6 -o ConnectionAttempts=1 \
  -o StrictHostKeyChecking=yes \
  -o UserKnownHostsFile="$PI_ROOT/runs/portable-pipeline-handoff-2026-11-03/mac-known-hosts.verified-public" \
  josemosciaro@100.100.101.1 'hostname; id -un'
```

The known-host file is a public pin independently checked against the Mac's local
public host key. Do not copy private keys, disable host checking or automatically
replace a changed pin. Both devices must be awake, reachable and authorized.
Working SSH does not make a Codex execution connector independent of the Mac or
establish university API authentication.

## Next support requirement, not another trial

Mac-independent Pi access requires a gateway-compatible authentication/client path
for this ARM64 Debian host and an explicitly approved user-visible GUI handoff.
University ICT confirmation or a supported client/platform is the next support
step. OpenConnect's external-browser option is not a generic HTML/SAML converter;
a blind Cisco CLI install, cookie wrapper, OS spoof or repeated password attempt
is not a demonstrated fix. New software, remote-access settings, routes, tunnels
or authentication trials need their own concrete authorization.

There is no measured speed gain from the unfinished direct route. Its potential
benefit is Mac independence; throughput must be measured only after an actual
working authenticated pipeline exists.

Evidence: [network follow-through index](archives/2026-11-03/NETWORK_FOLLOWTHROUGH_INDEX.json),
[probe outcome](archives/2026-11-03/network-followthrough/SSO_PROBE_RESULT.md),
and [initial verified routes](archives/2026-11-03/pi-audit/CONNECTIONS.md).
