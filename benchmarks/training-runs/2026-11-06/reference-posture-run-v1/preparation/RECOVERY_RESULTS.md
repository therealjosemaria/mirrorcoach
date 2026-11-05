# Recovery result and preparation publication audit

## Measured recovery result

The recovered inputs pass the usable-family preparation minimum: **60 of 65 frames usable, eight fit families with usable bottoms and four calibration families with usable bottoms**. Source admission contains thirteen families (nine fit, four calibration); Hawkes remains in the frozen source packet but contributes no usable frames. Thus usable coverage is twelve families, not thirteen.

Three existing CrossFit bottom PNGs were transferred from their previously extracted, independently reviewed source packet. Root performed three new pose calls; all three were usable. This preparation worker made zero calls, opened no new sources and performed no new frame extraction. The original sixty-two input rows, including all five rejected measurements, remain unchanged. The packet is 20,941,935 bytes and contains thirteen source recordings, within the twenty-source and fifty-MiB limits.

This is a source/measurement readiness result, not a claim that reference fitting, evaluation or coaching delivery has passed. Root reviewed pose overlays; this count audit independently joins the frozen source labels to recovered13-FEATURES.json.

| Source | Role | Usable / input frames | Usable / source bottom frames |
|---|---|---:|---:|
| `9Jg8CGu0VHE` | calibration | 5/5 | 2/2 |
| `B1-PSPaVhFs` | calibration | 5/5 | 2/2 |
| `HFnSsLIB7a4` | fit | 2/2 | 2/2 |
| `MdUaeVJGyR0` | fit | 6/6 | 2/2 |
| `TzeD7vRnThs` | fit | 5/6 | 3/3 |
| `WTaypN04omQ` | fit | 7/7 | 2/2 |
| `_cejdPlc4qw` | fit | 5/6 | 2/2 |
| `ckvHymGK3s0` | calibration | 7/7 | 2/2 |
| `iIIqHDGH0B8` | calibration | 6/6 | 1/1 |
| `l83R5PblSMA` | fit | 5/5 | 2/2 |
| `oN0mB5oLXHY` | fit | 0/3 | 0/3 |
| `rMvwVtlqjTE` | fit | 3/3 | 3/3 |
| `t_QsjDtqHN4` | fit | 4/4 | 2/2 |

All three Hawkes bottom rows retain the extractor rejection reason: required point not visible within the two-pixel margin. Todd and Paul each retain one rejected standing row; both still have usable bottoms. The rejection is a measurement admission result, not a form-fault label.

Evidence: `RECOVERED_PACKET.json`, `RECOVERY_PACKET_VERIFICATION.json`, `USABLE_FAMILY_AUDIT.json`, `CROSSFIT_REPLACEMENT_AUDIT.json`, and parent `recovered13-FEATURES.json`. Earlier FINAL reports remain historical and unchanged.

## Publication scope audit

The preparation directory has thirty-eight publication-candidate text files including this report: twenty-six JSON files, seven Python helpers, two shell transfer helpers and three Markdown reports. The exact list follows. No binary media, weights, image pixels, audio, raw video or raw landmark arrays appear in these files. JSON keys and text were inspected for raw landmark payloads, embedded data URIs, private-key markers and common credential/token fields or prefixes; none were found. This is a bounded content audit, not a general secret-detection guarantee.

The JSON files include source IDs, hashes, timestamps, class labels, admission notes, historical exposure metadata and local/remote file-path references. Image paths and hash receipts are metadata; the referenced PNGs and source videos remain under ignored private storage or on the Pi. The shell helpers use the existing SSH alias and paths; they contain no key material or passwords. Raw feature/pose ledgers are outside this preparation directory. Source title and publisher metadata are not raw trainer media.

The generated `__pycache__/prepare_contacts.cpython-312.pyc` is bytecode, excluded from this text inventory and confirmed ignored by Git. It must not be staged. No Git mutation or media publication was performed in this audit.

### Exact preparation text-file inventory

- `ADDITIONAL_FRAME_LABEL_LOCK.json`
- `CARL_PENDING_PACKET.json`
- `CARL_TIMES.json`
- `COMBINED_PACKET.json`
- `CROSSFIT_REPLACEMENT_AUDIT.json`
- `EARLY2_PACKET.json`
- `FETCH_EXISTING_CROSSFIT.sh`
- `FETCH_SELECTED.sh`
- `FINAL_PACKET.json`
- `FINAL_RESULTS.md`
- `FINAL_SOURCE_REVIEW_LOCK.json`
- `FINAL_VERIFICATION.json`
- `NEXT_SCREEN_METADATA_PROPOSAL.json`
- `RECOVERED_PACKET.json`
- `RECOVERY_PACKET_VERIFICATION.json`
- `RECOVERY_RESULTS.md`
- `REMAINING30_METADATA_PROPOSAL.json`
- `REMAINING8.json`
- `RESULTS.md`
- `SCREEN2_LOCK.json`
- `SCREEN3_BATCH1_LOCK.json`
- `SCREEN3_REVIEW_STATE.json`
- `SOURCE_ADMISSION.json`
- `SOURCE_ADMISSION40.json`
- `SOURCE_SCREEN_LOCK.json`
- `TARGETED_SOURCE_TIMES.json`
- `UNIVERSITY_ADMISSION_DECISION.json`
- `UNIVERSITY_PENDING_PACKET.json`
- `UNIVERSITY_TIMES.json`
- `USABLE_FAMILY_AUDIT.json`
- `VERIFICATION.json`
- `build_packet.py`
- `prepare_carl.py`
- `prepare_contacts.py`
- `prepare_contacts20.py`
- `prepare_contacts5.py`
- `prepare_targeted.py`
- `prepare_university.py`

## Source attribution references

These credits cover the thirteen sources retained in the recovered packet, including the failed Hawkes input. Source titles and publisher names come from the frozen official registry; individual credentials and media reuse rights were not newly verified. Links identify the original source, not a permission grant. No original source media is proposed for this preparation publication.

| Source / original link | Publisher | Registry title | Use |
|---|---|---|---|
| [9Jg8CGu0VHE](https://www.youtube.com/watch?v=9Jg8CGu0VHE) | Get Fit Done (formerly This is Fit Workouts) | Bodyweight Squats | calibration |
| [B1-PSPaVhFs](https://www.youtube.com/watch?v=B1-PSPaVhFs) | We Lift You | How to: Bodyweight Squats (Air squats) | calibration |
| [HFnSsLIB7a4](https://www.youtube.com/watch?v=HFnSsLIB7a4) | Strength Side | Everyone should do this Basic Squat: Here's How | fit |
| [MdUaeVJGyR0](https://www.youtube.com/watch?v=MdUaeVJGyR0) | Washington Park Chiropractic | How to Perform a Squat / Part 3: The Air Squat | fit |
| [TzeD7vRnThs](https://www.youtube.com/watch?v=TzeD7vRnThs) | Todd Jarratt | Strength - Bodyweight Squat | fit |
| [WTaypN04omQ](https://www.youtube.com/watch?v=WTaypN04omQ) | Athletic Expression | (title not recorded in this registry entry) | fit |
| [_cejdPlc4qw](https://www.youtube.com/watch?v=_cejdPlc4qw) | Paul Sandburg Fitness | Air Squats | fit |
| [ckvHymGK3s0](https://www.youtube.com/watch?v=ckvHymGK3s0) | Dr. Carl Baird | The Air Squat  /  Beginner Bodyweight Squat Variation | calibration |
| [iIIqHDGH0B8](https://www.youtube.com/watch?v=iIIqHDGH0B8) | Shapeshift Wellness | (title not recorded in this registry entry) | calibration |
| [l83R5PblSMA](https://www.youtube.com/watch?v=l83R5PblSMA) | PureGym | Leg exercise - How to bodyweight squat | fit |
| [oN0mB5oLXHY](https://www.youtube.com/watch?v=oN0mB5oLXHY) | Mathew Hawkes | (title not recorded in this registry entry) | retained failed fit source |
| [rMvwVtlqjTE](https://www.youtube.com/watch?v=rMvwVtlqjTE) | CrossFit | The Air Squat | fit |
| [t_QsjDtqHN4](https://www.youtube.com/watch?v=t_QsjDtqHN4) | Healthfx Physiotherapy | Body Squat, a physiotherapy perspective | fit |

Repository attribution and media boundaries are recorded in `THIRD_PARTY.md`, the official `family-split-v4.json`, `FINAL_SOURCE_REVIEW_LOCK.json`, `SCREEN3_BATCH1_LOCK.json` and `CROSSFIT_REPLACEMENT_AUDIT.json`. The older THIRD_PARTY text includes inference-only restrictions for historical creator acquisitions; it should not be read as newly establishing training or redistribution permissions for these thirteen sources. This report grants none. Current authorized reference fitting and any later final review-video publication require the parent cycle to retain their appropriate provenance and scope.

Checks repeated: all sixty-five recovered row IDs and packet hash match the measured result; source admission is nine fit plus four calibration families, usable bottom coverage is eight plus four; no family crosses those roles. Historical FINAL reports were not edited.
