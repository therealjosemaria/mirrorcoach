# Custom instrumentation review — not a live-ready client

## Outcome

The smallest client-only patch is insufficient for the exact requested guarantee. The daemon owns the native pending GetSecrets call; the GUI owns the TLS client. Reliable positive evidence requires hooks in **both components**, plus a trusted correlation path. No replacement binary, library, daemon, hook, IPC listener or live session was installed or executed.

Implemented offline: `instrumentation_contract.py` and ten tests. Events contain only role/kind enums, integer sequence/request/session-generation IDs and monotonic timestamps. There is no field for strings, auth data, buffers, cookies, headers, certificate contents or URLs. The reducer requires independently authenticated producer roles, fresh native-pending and same-generation TLS I/O evidence after normal trust verification. End/error/replay is terminal. This is a tested contract for proposed instrumentation, **not installed instrumentation or evidence of an actual live request**. Together with prior tests, **34 tests pass**.

## New source finding: why an applet-only pending flag is unsafe

In upstream NetworkManager1.52.1, `nm-secret-agent.c`:

- `_dbus_call_cb`362–385 finishes the asynchronous call and invokes `_call_id_invoke_callback(..., FALSE, TRUE)` on a non-cancellation error, including a timeout.
- `_call_id_invoke_callback`183–218 unlinks the daemon request and frees it when requested.
- `nm_secret_agent_cancel_call`475–523 is a separate path which sends the explicit CancelGetSecrets call.

Thus the reviewed timeout-completion path itself does not send CancelGetSecrets. This supports the orphan-window mechanism seen in trial10 and explains why observing an applet's internal request alone is insufficient. It does not establish the reason for the university TLS error. The installed downstream Raspberry Pi patch set has not been diffed against these upstream functions; retain that qualification.

## Exact proposed hook map — design only, no source patch applied

1. **Native NetworkManager daemon:** in `nm_secret_agent_get_secrets`, after the call is queued with its normal120000ms deadline, publish a local opaque request ID and PENDING. Emit bounded PENDING heartbeats from the daemon's existing main context only while that call remains linked. Emit ENDED before unlink/free in every success/error/cancel path. Do not read, serialize or pass the settings/secrets GVariant to diagnostics. Scope by an explicitly configured trial connection and agent, not all machine connections. The daemon heartbeat—not an applet flag—would establish the actual pending request.
2. **OpenConnect GnuTLS client:** allocate a new TLS generation per HTTPS session. At `verify_peer`2126–2230 distinguish the normal trust/hostname path from any UI override; only the normal valid path can emit NORMAL_TRUST_PASSED. A certificate hash or successful handshake alone must not substitute for that result. In `openconnect_open_https`2251 onward, associate the HTTPS session with the configured trial request/helper. Emit OPEN/ENDED for session lifecycle. Emit IO_SUCCEEDED only after a positive HTTPS read or a completed successful HTTPS write, without passing any `buf`, length, text or payload to the emitter. Cover the separate line-read path (`openconnect_gnutls_gets`) as well as read/write wrappers; do not accidentally attest a DTLS session. All close/fatal-error/cancel paths invalidate the generation. Preserve all original verification, return values and timeouts.
3. **Correlation/receiver:** a scoped applet/helper change would carry only the local diagnostic request token and a dedicated nonblocking metadata channel. Authenticate the producer using kernel peer identity plus pinned executable/start identity; the Python contract's `authenticated_role` argument is an input requirement, **not an implemented authentication mechanism**. A root-daemon event and the exact helper's event must map to the pinned public ActiveConnection path. A drop, missing heartbeat or identity mismatch revokes readiness. Never route diagnostics through the helper's secret-bearing stdin/stdout.

No emitter may format a progress string, forward a GError message, use raw D-Bus monitoring, inspect TLS plaintext, intercept secret objects or copy browser state. A nonblocking metadata write failure must not change TLS acceptance or daemon call semantics; it only leaves the readiness observer blocked. Such source changes need careful thread/lifetime review, especially OpenConnect's GUI worker versus the daemon main loop.

There is also a usability limit: recent successful I/O establishes a past observation, not guaranteed future socket health. The current strict two-second freshness contract cannot keep a form READY during a long idle typing interval without new same-client activity. No extra keepalive/authentication request was introduced to manufacture that activity. A future review must define the honest user-facing claim (for example, “request pending; TLS last succeeded at…”) rather than promise an uninterrupted live-TLS sign-in window. The existing code deliberately loses readiness when evidence goes stale.

## What the offline tests establish

The new tests reject absent normal trust, certificate-only evidence, stale native heartbeat, a replacement TLS generation using old trust, wrong producer role, replay, text fields and extra secret fields. Native timeout/end and TLS failure remain terminal even if a client continues emitting successful I/O. A fully synthetic valid sequence is accepted. These tests establish reducer behavior only; they do not prove hook coverage, peer authentication, binary correctness, a real pending call or actual VPN/TLS success.

Run without network, client binaries or credentials:

```sh
python3 -m unittest -q test_readiness.py test_public_nm_adapter.py test_instrumentation_contract.py
```

## Risk and next authorization boundary

An actual implementation would replace/rebuild part of privileged NetworkManager, not merely add a harmless GUI status widget. Deploying it normally requires daemon replacement/restart and can disrupt networking/Tailscale/SSH. That conflicts with the current no-network-change and preserve-connectivity scope. The scoped GUI trial approvals do **not** authorize that deployment. Private patched OpenConnect selection also needs exact build/loader provenance and testing; no packages or build dependencies were installed here.

Recommended next decision: do **not** ask Jose to enter credentials again on the current build. If pursuing this custom route, first authorize an **offline build/review only** of the exact two source components and dependency list, with no daemon installation/restart and no university connection. Then validate lifecycle/cancellation/trust hooks against isolated fake-call/fake-TLS harnesses and review the patch. Any later daemon deployment/restart or authentication needs separate exact approval and a recovery plan. A source-pinned VM/test host is safer for that integration than replacing the live Pi network daemon. No test host, VM or spend was provisioned.

This is a concrete scope limitation, not an approval rejection or a pending job. Standard-API negative detection remains available, positive readiness remains blocked, and direct Pi Qwen access is still unestablished. The working authorized Mac relay remains the practical path meanwhile.

## Evidence for Git/Word handoff

Official source archives and hashes are recorded in the prior evidence JSON. Focused source-review files were read only and are vendor reference material, not modifications. `source-hook-evidence.json` records their paths/hashes and hook locations. Prefer these compact findings, code, tests and manifest for integration; do not confuse an offline contract with a deployed client patch. No raw authentication logs or secrets were captured.
