# PureGym: fixed-chain visibility failure, cached diagnosis only

Original early test remains **FAILED: hips0/4usable**. FITTR foot affirmation
remains17/17supported. No alternate-chain coaching was calculated or substituted;
no new image/model calls or training. The ledger still has71reserved image calls.
The remaining six development-test recordings were not opened.

Source: **PureGym — Leg exercise - How to bodyweight squat**, `l83R5PblSMA`,
black-clad woman in a near-side view facing image-right. All20saved samples have
33image landmarks. No required point on either compared chain is clipped by the
unchanged2pixel margin. Missing pose and frame clipping are not the cause here.

## Exact rejection

The fixed historical chain is model-left **23/25/27/29/31**, selected for the
Healthfx source facing image-left. Its knee25visibility is below the unchanged
0.8threshold in every PureGym sample. Other ankle/heel confidence failures occur
as well. The original measurement function returns:
`observable=False`, `Hip, knee or foot is not sufficiently visible/in frame`.

| Observation | Fixed-chain minimum visibility | Role |
| --- | ---: | --- |
|3.6s|0.5072|Frozen anchor|
|4.0s|0.5857|Endpoint1|
|4.2s|0.6444|Endpoint2|
|4.4s|0.6629|Endpoint3|
|4.6s|0.6147|Endpoint4|

Across all20samples, fixed-chain minimum visibility spans0.3824–0.6629. The other
model-right chain24/26/28/30/32spans0.9424–0.9917, with no visibility or margin
failure. These are scalar diagnostic comparisons, not an alternative coaching pass.

The hip policy receives an unobservable anchor/current measurement and raises
`Admitted observable movement required` before assessing bend or hip direction.
Its image-right facing-sign support is therefore not reached; facing alone is
not the immediate arithmetic failure.

## Source-pixel interpretation and limits

A private overlay of cached3.6/4.4s source pixels and both cached chains is
consistent with model-right following the visible foreground leg and model-left
the more overlapped/obscured leg. Anatomical side labels are not independently
verified. This points to a source-specific fixed-limb assumption, not a general
pose-model failure or evidence that the woman needs a corrective cue. Higher
confidence alone also does not prove a geometrically correct movement estimate.

## One proposed next task, not executed

Perform a **cached-only limb-selection audit**: choose a visible leg from a frozen
setup observation, lock it through the same sequence, and verify identity and
visibility against the already saved PureGym/Healthfx/Washington evidence. Selection
must not depend on the desired coaching answer. Freeze a changed task contract
before evaluating revised hip guidance; preserve the original failed score.
No new inference, threshold lowering or training is needed for that audit.

`PUREGYM_DIAGNOSIS.json` contains each frame's confidence/margin checks plus actual
calls to the unchanged measurement function on the anchor and four endpoints.
Assertions verified the original results,71call ledger and protected policy hashes
remain unchanged. The overlay is private and excluded from Git.
