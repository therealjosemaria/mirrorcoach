# Final independent audit: visible-leg lock

**PASS:4/4 frozen endpoint checks match the expected visible hip-back movement.**
At4.0,4.2,4.4 and4.6s the actual response is:
"Good. Your hips are moving back as you lower."
This is four checks within one lowering sequence, not four repetitions or four
spoken messages. The replay proposes the sentence once; no speech was delivered.

The wrapper selects only from3.6s setup observability: use the historical left
chain if usable, otherwise the right chain if usable, otherwise stop. Desired
words, endpoint outcomes and future samples do not enter that choice. The same
right24/26/28/30/32chain remains fixed for17observations from3.6–6.8s. The three
earlier observations retain null selection and measurement. No extra teaching
claims are emitted during hold, ascent or standing. Expected answers are read
after the four predictions for scoring, not used to generate them.

The responses agree with the independently frozen expectations and sampled
leg-identity review. The original PureGym0/4 remains unchanged historical failure;
this is a separately named repaired-task result. Input-lock hashes verified.
Healthfx preservation is separately recorded; root owns the current full suite.

No new pose calls, sources, training or audible-delivery test occurred. This pass
does not establish anatomical calibration, automatic context detection, new-source
transfer, real correction accuracy, continuous live tracking or a four-component
general personal trainer. Exact responses, measurements and hashes are in JSON.
