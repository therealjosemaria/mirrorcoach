# Bounded supported-adapter investigation

Completed 2026-11-03. **No live VPN, credential attempt, agent registration, client instrumentation, route/profile/policy change or persistent access was performed.**

## Implemented supported portion

`public_nm_adapter.py` reads exactly three documented public properties of the pinned ActiveConnection object: `Uuid`, `State`, and VPN `VpnState`. Each command is an argument-vector `busctl get-property` call with a short deadline. It neither activates a connection nor calls GetSecrets/GetSettings, observes private messages, registers an agent, or reads client output. Missing objects, changed UUIDs, malformed values and query failures fail closed. The adapter leaves pending-secret and TLS evidence **unknown**, so NEED_AUTH cannot become READY through this adapter.

Six additional fake-runner tests cover the supported adapter; **24 total tests pass**. The adapter was not run against a live authentication request. The earlier read-only Pi cleanup verification remains the latest device status.

## Concrete API/source limits

| Candidate | What it establishes | Why it cannot provide the complete readiness signal |
| --- | --- | --- |
| Public ActiveConnection and VPN properties | Exact activation identity and coarse connection lifecycle | NEED_AUTH does not identify an outstanding GetSecrets call or its lifetime, and supplies no same-client TLS state. Implemented for negative/failure detection only. |
| SecretAgent GetSecrets / CancelGetSecrets | Native secret-request protocol | These are private calls to the registered secret agent; GetSecrets includes secret-bearing settings/results. They are not a public observer feed. No monitoring or proxy was installed. |
| nm-applet internal request callbacks | Native local request IDs, cancellation and completion | Source has request_new/get_secrets/cancel_get_secrets and internal GObject signals, not an external metadata endpoint. Access would require a reviewed client modification running inside the existing secret-handling process. Not implemented or presented as stock support. |
| libopenconnect 9.12 public API | Authentication-form, certificate-validation and text-progress callbacks for its embedding application | These callbacks live inside the owning client. The progress callback takes formatted text; the public header supplies no independent external attestation of live authenticated TLS I/O for another process. A peer certificate hash describes certificate identity, not a live transport or a completed normal trust decision. |
| Existing OpenConnect GUI progress pane | Human-readable client progress/errors | The installed source appends formatted text to a GTK buffer. Scraping this text or broad logs is not a typed, complete TLS-state protocol and risks exposing authentication context. Not used. |
| TCP/socket counters or a separate TLS probe | Transport activity or health of another connection | Neither proves the interactive helper's current TLS connection is viable. Never accepted as positive evidence. |

The current gate therefore **cannot honestly report live sign-in readiness with the stock installed APIs alone**. This is a concrete implementation limit, not a denied permission or a pending VPN process. The underlying TLS push-error cause remains unresolved; no new evidence identifies rejection, failed credentials, server closure or client cancellation.

## Source evidence

- Official OpenConnect 9.12 source archive: https://deb.debian.org/debian/pool/main/o/openconnect/openconnect_9.12.orig.tar.gz — SHA256 `a2bedce3aa4dfe75e36e407e48e8e8bc91d46def5335ac9564fbf91bd4b2413e`. `openconnect-9.12-public-api-evidence.json` records the public header's relevant declarations, including progress callback around766 and certificate/authentication callbacks around745/762. Read-only source download only; no installation or execution.
- Cached nm-applet `../official-source-inspection/applet-agent.c`: request allocation72–101, native request insertion475–477, cancellation514–545, internal signal declarations884–899.
- Cached `applet-vpn-request.c`: request completion269–288, child completion319 onward, auth helper spawn503 onward. The helper's stdin/stdout participate in the secret protocol; this investigation did not inspect those streams.
- Cached GUI `nm-openconnect-1.2.10-auth-dialog-main.c`: progress formatting1471–1487 and GTK-buffer insertion1441–1454.
- [Public ActiveConnection API](https://networkmanager.dev/docs/api/latest/gdbus-org.freedesktop.NetworkManager.Connection.Active.html)
- [Public VPN state API](https://networkmanager.dev/docs/api/latest/gdbus-org.freedesktop.NetworkManager.VPN.Connection.html)
- [Private SecretAgent protocol](https://networkmanager.dev/docs/api/latest/gdbus-org.freedesktop.NetworkManager.SecretAgent.html)

## Next decision for parent/integration owner

Do not launch another login using this as a complete readiness adapter. Integrate the tested public failure detector and retain the blocked positive gate. If further custom-client work is desired, first review the exact build/patch scope: an in-process emitter of allowlisted request lifecycle and TLS outcome enums with local IDs only, no formatted strings or secret objects. This is a custom diagnostic extension, **not** an available stock supported adapter, and its correctness/security would need independent review before credentials. Alternatively obtain university-supported ARM64 client/profile guidance and keep using the already-working authorized Mac relay meanwhile. No timeout extension, certificate bypass or credential transfer is proposed.

For Git/Word follow-up: incorporate this document, RESULT.md, the small Python modules/tests, source-evidence JSON and MANIFEST.json. Preserve the distinction between tested code and undeployed live integration. No media, weights, credentials or raw authentication logs are part of this deliverable.
