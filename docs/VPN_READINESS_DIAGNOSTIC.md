# VPN readiness diagnostic: tested offline, not deployed

This follow-up archives the investigation after the unsuccessful direct Pi VPN
work. It does not claim a repaired client, authenticated Qwen access or a new live
network result. No VPN, GUI, secret-agent registration or authentication was
started by this archival task.

## Finding

Trial 10 accepted activation at 08:03:25.608 UTC; native secret-request failure
appeared at 08:05:25.853 UTC, about 120.245 seconds later. Reviewed upstream
NetworkManager 1.52.1 code sets a 120,000 ms GetSecrets deadline. The timeout
completion path can finish/unlink the native call without CancelGetSecrets.
Installed Raspberry Pi downstream equivalence was not independently established.

The earlier controller latched readiness from a short-lived helper and retained
that identity after its interactive successor appeared. It failed to revoke
readiness when the native request ended. This supports the stale-window
explanation; a surviving dialog is not a live secret request. It does not identify
why gateway authentication failed, whether Login reached the gateway, or the
cause of the reported GnuTLS I/O push error. No credential verdict is justified.

## What was implemented and tested

- A controller recomputes evidence against activation path, UUID, request/session
  generation, helper identity and fresh verified same-client TLS evidence. Unknown
  evidence blocks readiness; failure/expiry is terminal.
- A Linux pidfd-based owned-dialog helper rechecks identity, executable, owner,
  request and process-start metadata. Synthetic tests inject fake signaling; no
  real process was signaled.
- A read-only adapter reads the public ActiveConnection Uuid, State and VpnState.
  It does not activate a connection, request secrets, inspect private messages or
  read authentication output. It leaves pending-secret/TLS evidence unknown.
- A proposed secret-free instrumentation contract uses role/kind enums, integer
  IDs/generations and monotonic time, with no auth strings, buffers or cookies.

The combined offline suite passes **34 tests**. These test state logic, identity/
PID reuse, evidence expiry and fake adapter responses; they are not a live client
fix or proof of sign-in readiness. The activation helper was compile-checked only
and is archived as non-deployed code. Do not execute it as a restoration step.

## Concrete limit and next decision

Stock public APIs cannot prove that the exact native request is still pending
and that the same interactive TLS client is currently viable after normal trust
verification. Applet-only pending flags, process liveness, socket counters and
separate TLS probes are insufficient. Correct positive instrumentation would need
hooks in both the native daemon and TLS client, plus authenticated correlation
and a deployment/recovery plan. That is a design requirement, not an implemented
or authorized patch. No replacement daemon, library, IPC listener or service was
installed. No routes, policies, profiles or credentials were changed.

Direct Pi VPN/Qwen remains unresolved. Preserve the previously verified Mac-assisted
transport distinction; no fresh authenticated inference was established here.
Do not retry passwords or deploy instrumentation automatically.

## Evidence and reproduction

The [archive](archives/2026-11-03/network-readiness-v1/RESULT.md) contains the
original result, adapter investigation, instrumentation review, own code/tests
and hashes. Upstream source files were not copied into Git; official source URLs,
hashes and reviewed hook positions are retained. Original source prose is dated
evidence rather than a new instruction to activate a client.

To rerun only the offline tests using an existing compatible Python environment:

```sh
cd docs/archives/2026-11-03/network-readiness-v1
python3 -m unittest -q test_readiness.py test_public_nm_adapter.py test_instrumentation_contract.py
```

Do not run nm_desktop_activate_checked.py or any historical trial script. The
archive verification records exactly what was tested and what remains absent.


## Operational decision after trial 12

Jose has stopped direct Pi VPN efforts and chosen to retain the existing
**Pi → Mac → university Qwen** route. Direct Pi access remains unresolved and is
not an ongoing task. Do not start another direct VPN trial, credential attempt,
client replacement or custom instrumentation effort from these archived notes.

Trial 12 used a fresh isolated stock-client request and the corrected GUI monitor
scan. It ended at the conservative 120-second cap without confirmed VPN access.
The user saw no visible response after Login; this does not establish password
rejection or a particular gateway response. Monitor/isolation/cleanup worked:
the trial profile and viewer exited, the normal panel returned, and default
route, DNS and Tailscale matched the baseline. No direct Qwen result was observed.
The proposed daemon/TLS-client instrumentation was not deployed.

The retained route depends on the Mac being awake, reachable through existing
SSH/Tailscale access and connected to its university VPN. Gateway requests also
need their existing securely provisioned API authentication; a fresh SSH shell
does not automatically inherit it. The latest route check verified transport
only, not a fresh authenticated inference. Cached preparation remains usable.

See the [trial 12 result](archives/2026-11-03/network-readiness-v1/TRIAL12_RESULT.md).
