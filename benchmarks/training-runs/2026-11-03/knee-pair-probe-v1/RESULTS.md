# Knee pair probe — invalid first answer, stopped

User authorized four fixed comparisons using unchanged step 152, no training,
no scope expansion and the card's budget/stop rules. The exact question, images,
checkpoint identities and parser were recorded before the first model call.

A: Healthfx side-view source t_QsjDtqHN4 at64.600s, less knee bend.
B: Same person/view at67.300s, more knee bend. Both exact full-body images match
the previous audit hashes and visibly support this relative comparison. This
source is an exposed local diagnostic, not fresh validation.

| Condition | Expected | Actual raw response | Result |
| --- | --- | --- | --- |
| A/B | second | First, second, similar, or uncertain. | Invalid; no single answer selected |
| B/A | first | Not run | Unmeasured |
| A/A | similar | Not run | Unmeasured |
| B/B | similar | Not run | Unmeasured |

Stopped immediately under the predeclared invalid-output rule. One response,
zero passes among attempted cases; the required four-condition pass was not met.
Do not describe this as four measured wrong answers, select second from the echoed
list, rewrite the prompt or spend the remaining calls on retries. No further
images/models/recordings, teacher calls, downloads, dependencies or training.

Actual runner elapsed11.23s; generation0.72s. Model parameters and base/adapter/
optimizer checkpoint files hash unchanged. No optimizer was instantiated and no
checkpoint was created. Two input grids[1,12,24]were recorded. This paired-still
interface was not trained; the invalid answer does not establish visual inability,
wrong knee perception, coaching quality or generalization. The failed behavior
is selecting one requested answer. No inference result exists for the controls.

Three new mechanism tests passed; full suite387tests plus four subtests passed
with the existing configuration warning. These verify the runner, not perception.
Raw evidence is in declaration.json,responses.json,summary.json. Checkpoint tensor
and image payloads are not published. The exact runner hash is in the declaration.

Review: the small scope prevented an open-ended retry loop and kept the failure
cheap. This is bounded negative evidence, not positive product progress. A future
attempt would need one explicitly declared answer-format hypothesis and its own
small cap; no model change, extra training or broader comparison is justified by
this output. No next run or prompt change is authorized by this result.
