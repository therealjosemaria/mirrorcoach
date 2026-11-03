# Pi VPN authentication result and next supported path

2026-11-03: operator stopped the second foreground client at03:26:56UTC after parent relayed repeated unsuccessful login-form submissions. No more credential attempts or automatic retries are allowed. OpenConnect is installed; no OpenConnect process orusyd0 remains. Default route,Tailscale route andDNS are unchanged. `trial-state.json` uses `cancelled_by_user=true` for SIGINT; here that signal was sent by the operator at parent's explicit stop request, not an attribution of an action toJose.

## Evidence, not a password verdict

Parent supplied sanitized user-visible evidence: validTLS to vpn.sydney.edu.au, initial404 followed by302 to`/+webvpn+/index.html`, group`cloud_idp`, then HTMLusername/password formPOSTs returning the same form. Bothfulluniversityemail andUniKey were tried; fouruser submissions reported, noMFA/success. Password values were not supplied or retained. These facts do not distinguish invalid credentials from an incompatible authentication method, and do not proveSAML merely from the group name. No more guesses should be made.

Both trial commands omitted`--external-browser`: they offered terminal form authentication, not an explicitly configured native browserSSO handler. That omission was an incomplete setup for a potential cloud-IdP browser flow. Continuing to ask for passwords was not an appropriate diagnostic after the form loop became clear. We cannot prove from the existing sanitized output that adding a browser flag alone will fix this gateway.

## Documented distinction

OpenConnect's native `--external-browser=BROWSER` applies only when the gateway offers its supported`single-sign-on-external-browser`method. It is not a generic converter for arbitrary HTML/SAMLforms. [`OpenConnect manual`](https://www.infradead.org/openconnect/manual.html).

Cisco distinguishes embedded browserSAML from headend-enabled external browserSAML; its admin guide says embedded browserSAML is not supported inCLI mode. InstallingCiscoCLI alone therefore is not a demonstrated solution. [`Cisco authentication guide`](https://www.cisco.com/c/en/us/td/docs/security/vpn_client/anyconnect/Cisco-Secure-Client-5/admin/guide/b-cisco-secure-client-admin-guide-5-1/m_configure_vpn_access-noth.html).

CiscoARM64 packages exist, but theARMOSmatrix lists Ubuntu22.04/24.04 andRHEL8/9, not thisPi's Debian13.3. Do not describe officialCisco on this precisePiOS as a verified supported configuration. [`Cisco OS/package matrix`](https://www.cisco.com/c/en/us/td/docs/security/vpn_client/anyconnect/Cisco-Secure-Client-5/release/notes/release-notes-cisco-secure-client-5-1.html).

Sydney documentsUniKey/OktaMFA; its current detailedCampusVPNKB did not render readable instructions in the public fetch. No university endorsement ofOpenConnect or specificheadlessSSO flow was verified. [`Sydney SSO/MFA`](https://www.sydney.edu.au/students/log-in-to-university-systems.html).

## Concrete next option on the current Pi — not launched

Read-only checks show anexisting graphicalPi session (`labwc`,`Xwayland`,Wayland socket`wayland-0`) and installedChromium/Firefox. Thus a nativePi browser handler is feasible in principle without another package, but **no usable remote GUI handoff forJose has been established**.

If user explicitly authorizes a browserSSO trial after this pause, configure a browser handler that launches the existingPi browser asjmos0905, notroot (no`--no-sandbox`), using its current graphical session. UseOpenConnect's supportedexternal-browser method, select the observedcloud_idpgroup, disable terminal-password fallback with`--no-passwd`, and retain the exact route/default/DNS/Tailscale guard. First verify the gateway actually negotiates that method; otherwise stop. Do not force legacy auth, spoofOS/client version, copy cookies, run third-partySSO wrappers or alter the server.

Jose would complete oneUniKey/Okta interaction in that securePi browser/approvedremoteGUI. This is **not** a verified login link that can simply be opened inMac's browser: client/session callback state may belong toPi. Never paste SAMLrequests, authcookies or callbacktokens inchat. No browserSSO authentication was started during this diagnosis. No other installer is currently needed/authorized.

If only a vendor/campus-supported configuration is acceptable, obtainSydneyICT confirmation of anapprovedARM64Debian13 GUI client/profile first, or useCiscoGUI on a listed supportedOS; anOSreimage is outside this task. The already testedPi→MacSSH→MacCiscoVPN route remains the working path meanwhile. A directPiVPN success and aMac-independentQwen login cannot currently be claimed. QwenAPIcredentials remain a separate secure-handoff requirement even afterVPN works.

## State files for owner

Pi:`$PI_ROOT/runs/portable-pipeline-handoff-2026-11-03/network-followthrough/vpn-trial-02-2026-11-03/`. Parent should report this as anunsuccessful terminal-authentication trial with preserved networking, not as a bad-password diagnosis. `Pi-VPN-Login.command` is now paused/informational; prior launchers/scripts/receipts remain preserved for history, not authorized to rerun.
