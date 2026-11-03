# Stale readiness repair — code and tests only

No VPN, GUI, authentication, profile, policy, route or credential operation was started by this repair. Nothing was committed/pushed by this worker. Historical executed runners remain unchanged as evidence; **do not rerun trial10**. This replacement gate is staged for integration, not a claim of a working direct-Pi VPN.

## Diagnosis and its limits

Trial10 activation was accepted at 08:03:25.608 UTC. NetworkManager reported its secret request failed at 08:05:25.853 UTC, approximately 120.245 seconds later. This preceded the outer watchdog. Upstream NetworkManager 1.52.1 `src/core/settings/nm-secret-agent.c:432` supplies `120000` milliseconds to the asynchronous GetSecrets D-Bus call; `nm-agent-manager.c:830` reports no remaining agents when its candidates are exhausted. The source archive SHA256 is `8997dafb8131599134f75ecb2fcdc2d3ea977129796f2ea8b628a05702e6b7de`; focused excerpts are in the adjacent `networkmanager-1.52.1-timeout-evidence.json`.

This is strong evidence for the native secret-agent deadline, consistent with the installed 1.52.1 Raspberry Pi build; downstream patch equivalence has not been independently established. “No agents were available” is the final exhaustion message, not proof that the isolated applet never registered. A pending GUI child is not a completed agent reply. Storage isolation and a 15-minute outer watchdog do not extend that native call.

Our concrete bug: trial10 latched readiness from short-lived helper1700761, then continued tracking that PID after interactive helper1700777 replaced it. Its loop recorded native state but never revoked readiness when the request ended. The form remained visible after its owning request had failed. This explains the stale window and misleading readiness. It does **not** prove why the gateway exchange failed to complete before the native deadline.

The user reported Login did nothing and later a TLS push error. GnuTLS defines this as an I/O push error; it does not identify a bad password, certificate failure, server rejection or whether Login reached the gateway. TCP ESTAB and byte counters do not prove a live TLS session. We have not read authentication payloads to resolve that uncertainty.

## Staged changes

- `readiness.py`: recomputes readiness from an exact activation path, UUID and secret-call generation; requires current interactive helper identity, isolation, explicit no-save setting and fresh same-client verified TLS I/O evidence. Unknown evidence blocks readiness. Lost evidence after readiness, a native failure, stalled monitoring, TLS error or the conservative 120-second bound stops the controller, closes verified owned dialogs and emits a metadata-only notification. Terminal states cannot restart themselves.
- `owned_dialog.py`: Linux pidfd closure revalidates UID, executable, UUID, interactive flag, exact private XDG paths, parent PID and process start ticks. It cannot signal a successor that reused the PID and does not kill a process group.
- `nm_desktop_activate_checked.py`: compile-checked successor to the prior activation helper. Captures the public ActiveConnection object path returned by ActivateConnection and an early monotonic activation timestamp atomically; explicitly reports that readiness is not established. **Not executed.**
- `test_readiness.py`: 24 tests passed on Mac, with fake closers and synthetic metadata; no real process was signaled. Includes the observed trial10 sequence, helper replacement, timeout, evidence loss, PID reuse, wrong UUID/request, save-password gating, TLS error and closure failure notification.

Reproduce tests without networking or authentication:

```sh
cd /Users/josemosciaro/Documents/Codex/2026-11-02/task/pipeline-handoff-2026-11-03/network-followthrough/readiness-repair
python3 -m unittest -v test_readiness.py test_public_nm_adapter.py
```

## Remaining integration blocker — do not claim live readiness

The installed GUI exposes its progress in a GTK text buffer. Its public NM ActiveConnection/VpnState API does not expose the lifetime/generation of an individual pending secret-agent D-Bus call, nor prove the TLS state of the actual interactive helper. The new code deliberately does **not** fabricate these inputs from public state, elapsed time, socket counters, an unrelated TLS probe or a visible form. Its positive fixture is synthetic and does not establish VPN success.

An authorized, reviewed metadata-only adapter is still needed before another live test can satisfy the requested readiness contract. It must emit pending/cancelled/completed secret-call lifecycle and same-client TLS verification/I/O/error events, keyed to the exact request/helper, without exposing raw D-Bus secret maps, logs, headers, URLs, passwords or cookies. Broad D-Bus monitoring and raw client-output capture are unsuitable because they can contain secrets. No such instrumentation was installed or enabled here. The controller requires a <=2-second heartbeat; a production owner must wire it to the existing independent restoration watchdog and a local user-visible notifier. Do not present this module alone as deployed production protection.

Proposed next step, **not started**: review a narrowly scoped official-source diagnostic adapter that emits enums and local request identifiers at the existing secret-agent lifecycle/progress callbacks, then test it credential-free with fake events before considering one separately approved private sign-in. Preserve upstream timeouts and TLS checks. A local readiness signal avoids consuming the native two-minute request budget in a cloud conversation. If the legitimate SSO flow cannot complete with supported behavior, seek the university-supported ARM64 client/profile rather than increasing timeouts or weakening authentication.

## Final read-only Pi verification

SSH succeeded. No openconnect, nm-applet, auth-dialog or wayvnc processes; no temporary trial profile or runtime. Normal panel1715161 is present. Tailscale service is active. Default and Qwen routes currently use eth0 via192.168.1.1; no direct university tunnel is established. Earlier cleanup receipt records matching DNS/default/Tailscale baselines. No new job remains from this repair.

## Primary references

- [NetworkManager 1.52.1 upstream archive](https://deb.debian.org/debian/pool/main/n/network-manager/network-manager_1.52.1.orig.tar.bz2)
- [SecretAgent GetSecrets and CancelGetSecrets contract](https://networkmanager.dev/docs/api/latest/gdbus-org.freedesktop.NetworkManager.SecretAgent.html)
- [VPN state interface](https://networkmanager.dev/docs/api/latest/gdbus-org.freedesktop.NetworkManager.VPN.Connection.html)
- [GnuTLS error codes](https://www.gnutls.org/manual/html_node/Error-codes.html)
- GUI source: `../official-source-inspection/nm-openconnect-1.2.10-auth-dialog-main.c`, progress callback around1440–1485. This shows a GTK log destination, not a sanitized machine-readable TLS readiness channel.

Follow-up: see ADAPTER_RESULT.md for the completed bounded investigation and the implemented supported public failure-state adapter. Positive secret-request/TLS readiness remains blocked.
