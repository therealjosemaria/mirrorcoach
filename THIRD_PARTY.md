# Third-party provenance

Audit date: 29 October 2026. Root project code has no distribution licence selected yet.

| Component | Inspected revision | Licence / terms | Incorporated here |
| --- | --- | --- | --- |
| [Exercise Form Correction](https://github.com/shahmir2004/exercise-form-correction) | `b1e56f009f4db193514216914ddb4b69c49c684a` | MIT; copyright 2026 Muhammad Shahmir Ahmed; see retained licence | `backend/pipeline/rep_counter.py` adapted as `mirrorcoach/vendor/rep_counter.py` |
| [AI Gym Coach](https://github.com/Feki-Tech/ai-gym-coach) | `6400cb23b1cf68be3d83f2eeadeab05984d6cfbe` | No licence file found in recursive tree; permission unresolved | None. Temporary audit/test checkout only, outside this repository |
| [Meta DAT iOS](https://github.com/meta/meta-wearables-dat-ios) | `bbae597cd1c748cd29b9375a1624a8d75b1c9e14` | Custom developer terms referenced by LICENSE; not MIT | None. Integration instructions point to upstream sample |
| Apple Vision / AVFoundation | System frameworks; actual iOS version must be recorded on hardware | Apple platform terms | Imported by experimental native bridge; no framework binaries vendored |
| Python standard library | Python >=3.11; tested 3.13.5 | Python Software Foundation licence | Runtime dependency |
| pytest | 9.2.0 | MIT | Development dependency only |

The upstream MIT licence is retained at `mirrorcoach/vendor/LICENSE`. Its original
counter has two focused changes: `update(..., timestamp=...)` accepts capture/replay
time and defaults to a monotonic clock; completed `RepData` carries that same time.
This avoids wall-clock replay timing and global clock patching. The wrapper narrows
the upstream counter's flex/extension zones to 60/150 degrees and resets motion
state after low confidence, identity changes or capture gaps. The wrapper's thresholds
are experimental, not trainer-validated measurements.

No third-party pose model weights, gym videos, training data, or proprietary
competitor code are incorporated. Recheck the exact revision and model-asset terms
before adding dependencies. The signed-in Meta terms were unavailable to this audit;
their commercial-use conditions remain unresolved.
