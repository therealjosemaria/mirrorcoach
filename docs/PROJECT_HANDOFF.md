> Historical vision document from 29 October 2026. Its “engineering setup next”
> status, conversational examples and bilingual ambitions are not the current
> training state. Continue from [TRAINING_HANDOFF.md](TRAINING_HANDOFF.md),
> `../AGENTS.md` and `TRAINING_PROTOCOL.md`. Current student output is English only.

# PROJECT HANDOFF — Meta AI Personal Trainer

**Project codename:** MirrorCoach (working title)  
**Date:** 29 October 2026  
**Status:** Research completed; engineering setup next  
**Target hardware:** Ray-Ban Meta Gen 1 + iPhone  
**Industry:** AI Fitness / Wearable Computing / Computer Vision

## 1. Product vision

Build a real-time, conversational artificial intelligence (AI) personal trainer using Meta smart glasses.

The user wears Meta glasses while exercising, preferably facing an ordinary gym mirror.

The glasses continuously provide first-person video to a computer-vision system. The system recognizes the user's reflected body, identifies exercises, analyzes movement and provides immediate spoken coaching through the glasses' speakers.

The experience must be hands-free.

**Core vision:**

> Transform any ordinary gym mirror into an intelligent personal-training system using Meta smart glasses.

This should eventually function like a real human personal trainer, not simply a repetition counter.

### Example interaction

User: "Let's do shoulders today."

AI: "We'll start with dumbbell shoulder presses. What weight are you using?"

User: "Twenty kilograms."

AI: "Good. Let's aim for ten controlled repetitions."

The user begins exercising.

AI: "Five reps. Keep your elbows aligned."

AI: "Eight. You're shortening your range of motion."

AI: "Ten. Set complete. Rest for ninety seconds."

The workout is automatically recorded, and the trainer remembers previous sessions.

## 2. Essential requirements

### A. Visual understanding

- Stream live video from the Meta glasses camera.
- Detect the user in an ordinary mirror.
- Track skeletal landmarks and joint angles.
- Recognize exercise types automatically.
- Identify repetitions and sets.
- Estimate movement speed, range of motion and symmetry.
- Detect exercise-specific technique deviations.
- Track multiple exercises throughout a workout.

### B. Conversational coaching

- Receive spoken commands through the glasses.
- Respond through the glasses' speakers.
- Give contextually relevant corrections while exercising.
- Avoid excessive or repetitive instructions.
- Provide guidance during rest intervals.
- Allow natural conversations and questions.
- Remember user preferences, workouts and progress.

### C. Personal training intelligence

- Generate workout plans.
- Track weights, sets, repetitions and rest intervals.
- Recommend progression based on performance history.
- Adjust training sessions based on fatigue and completed work.
- Offer personalised feedback grounded in observed movements.
- Explain exercise technique upon request.

### D. User experience

- Hands-free operation after session activation.
- No requirement to hold or interact with the phone during exercise.
- Audio-first interaction.
- Minimal interface.
- Real-time responses.
- Support both English and Spanish eventually.

## 3. Existing GitHub repositories to investigate

We should reuse existing implementations wherever licences permit, rather than developing everything from scratch.

### Repository A — Meta Wearables Device Access Toolkit

https://github.com/meta/meta-wearables-dat-ios

**Owner:** Meta

Official iOS software development kit (SDK) for integrating Meta glasses with mobile applications.

Capabilities include:

- Camera access and video streaming.
- Microphone and audio capabilities.
- Motion sensors.
- Device connection and session management.
- Sample applications.
- Mock-device testing.

**Use:** Foundation for connecting our application to the glasses.

### Repository B — AI Gym Coach

https://github.com/Feki-Tech/ai-gym-coach

**Owner:** Feki-Tech

Existing fitness coaching implementation using Python, MediaPipe, OpenCV, native iOS and Android components.

Reported features:

- Nine exercises.
- Pose estimation.
- Repetition counting.
- Movement tempo measurement.
- Exercise-form evaluation.
- Voice feedback.
- Conversational AI.
- Workout tracking.
- Automated tests.

**Use:** Evaluate as a reference implementation and potential movement-analysis foundation.

Before copying code, inspect the repository's licence and applicable permissions.

### Repository C — Exercise Form Correction

https://github.com/shahmir2004/exercise-form-correction

**Authors:** Muhammad Shahmir Ahmed and Abdullah Azher Chaudry

Python FastAPI backend with a browser-based test frontend.

Capabilities:

- Exercise classification.
- Repetition counting.
- Pose analysis.
- Form evaluation.
- WebSocket communication.
- Automated backend and frontend tests.
- Video replay testing.

**Licence:** MIT, permitting reuse and modification subject to its terms.

**Use:** Compare or adapt exercise recognition, classification and form-evaluation algorithms.

### Additional technology to investigate

- Google MediaPipe Pose.
- Apple Vision body-pose detection.
- MoveNet.
- OpenCV.
- On-device machine learning through Core ML.
- Real-time speech recognition.
- Low-latency text-to-speech.
- Multimodal large language models.
- Video-based exercise recognition datasets.

Do not select a model until available benchmarks have been reviewed.

## 4. Competitors and commercial references

### Hyprtrphy

The closest identified direct competitor.

Developing a strength-training experience for Meta smart glasses involving exercise tracking, repetitions and movement analysis.

Public demonstrations and beta-testing announcements exist.

https://www.reddit.com/r/RaybanMeta/comments/1vc4ftd/introducing_hyprtrphy_a_strength_training_app_for/

**Action:** Request beta access and benchmark against our intended product.

### RepFlows.ai

Existing fitness application with Meta-glasses repetition counting and form detection on its roadmap.

https://www.repflows.ai/

### MAGIC AI

Established commercial AI fitness-mirror company.

Strong reference for exercise analysis, commercial demand and coaching capabilities.

https://www.magic.fit/

### Repmirror

Camera-based exercise analysis and spoken correction.

https://www.repmirror.ai/

**Action:** Test available products and document their behaviour. Use observational competitive analysis and authorised interoperability research rather than extracting proprietary code.

## 5. Proposed technical architecture

### Layer 1 — Smart glasses

Hardware: Ray-Ban Meta Gen 1.

Responsibilities:

- Capture first-person camera footage.
- Receive spoken instructions.
- Play audio feedback.
- Supply available motion signals.

### Layer 2 — Native mobile application

Initial platform: iOS.

Technology: Swift, SwiftUI and Meta Wearables SDK.

Responsibilities:

- Maintain glasses connectivity.
- Receive camera frames.
- Manage microphone and speaker routing.
- Run lightweight local inference.
- Maintain workout sessions.
- Communicate with optional AI services.

### Layer 3 — Computer vision

Initial approach: Body-pose estimation with joint landmark extraction.

Pipeline:

Camera frame → mirror/person detection → pose estimation → landmark tracking → temporal smoothing → exercise classification → repetition counting → form evaluation.

The mirror is central to the intended experience.

Investigate reflection-aware pose detection, left/right landmark mapping and multi-person tracking when other gym users are visible.

### Layer 4 — Movement intelligence

Develop independent exercise-analysis modules.

Each module contains:

- Exercise recognition.
- Movement phase detection.
- Repetition counting.
- Joint-angle measurements.
- Exercise-specific rules.
- Technique deviation classification.
- Confidence scoring.

The module should produce structured observations instead of conversational text.

Example:

Exercise: Dumbbell curl  
Repetition: 8  
Movement phase: Lowering  
Observation: Excessive shoulder movement  
Confidence: 0.93

### Layer 5 — Conversational intelligence

A language model receives structured movement observations, workout history and user instructions.

It determines when to speak and which feedback is most useful.

The model should explain corrections, guide sessions and answer questions.

Exercise detection and counting should not depend entirely on the language model.

### Layer 6 — Audio feedback

Convert coaching responses into speech and route the audio through the glasses.

Use short corrective messages during active repetitions and longer conversational responses during rest.

### Layer 7 — Workout memory

Persist:

- Exercise history.
- Weights and repetitions.
- Training plans.
- Personal settings.
- Performance trends.
- Technique improvements.

Prefer local-first storage initially, with optional cloud synchronisation later.

## 6. Development phases

### Phase 0 — Repository and technology audit

1. Inspect the three priority GitHub repositories.
2. Record licences, dependencies and platform compatibility.
3. Evaluate which algorithms and components can be reused.
4. Run existing tests.
5. Benchmark existing exercise-recognition systems using sample gym footage.
6. Document reusable code and any required rewrites.

**Deliverable:** Technical audit and implementation decisions.

### Phase 1 — Glasses integration

1. Configure Meta developer access.
2. Install Meta's sample iOS application.
3. Connect the first-generation glasses.
4. Start live camera streaming.
5. Display the live feed on the iPhone.
6. Establish audio feedback through the glasses.

**Deliverable:** Live glasses-to-phone video and phone-to-glasses audio demonstration.

### Phase 2 — Mirror-based pose estimation

1. Position the wearer facing an ordinary gym mirror.
2. Detect the reflected body.
3. Identify skeletal landmarks.
4. Display skeletal tracking on the iPhone for debugging.
5. Measure landmark tracking stability.
6. Correct landmark orientation where necessary.

**Deliverable:** Reliable reflected-body tracking during a selected exercise.

### Phase 3 — First live exercise coach

Start with dumbbell curls.

1. Recognize the exercise.
2. Count repetitions.
3. Measure joint movement.
4. Detect agreed technique deviations.
5. Generate feedback.
6. Speak through the glasses in real time.
7. Record the completed set.

**Deliverable:** A complete ten-repetition workout demonstration.

Initial performance targets:

- At least 95% rep-count accuracy on the chosen test set.
- Median feedback latency below one second for short corrective cues.
- No manual phone interaction during the set.

These are target metrics requiring validation.

### Phase 4 — Multiple exercises

Add:

- Squats.
- Shoulder presses.
- Lateral raises.
- Dumbbell rows.
- Lunges.
- Other common gym exercises.

Build automated exercise switching and workout-session continuity.

### Phase 5 — Conversational trainer

Introduce:

- Natural-language workout guidance.
- Voice-controlled exercise selection.
- Personalised training plans.
- Session memory.
- Performance progression.
- Adaptive coaching frequency.

### Phase 6 — Product validation

Test with actual gym users.

Measure:

- Rep-count accuracy.
- Form-detection precision and recall.
- Audio-feedback latency.
- Battery consumption.
- Session completion rate.
- User retention.
- Perceived coaching usefulness.

Use labelled workout recordings and qualified trainer review to evaluate technique feedback.

## 7. Repository strategy

Create our own Git repository with a modular architecture.

Suggested structure:

    mirrorcoach/
      ios/
      vision/
      exercise-engine/
      coaching/
      speech/
      workout-data/
      benchmarks/
      research/
      tests/
      docs/

The iOS application is the central integration point.

The exercise engine should be independent of the video-capture hardware so it can accept frames or pose landmarks from other devices in the future.

### Reverse-engineering strategy

Reverse engineering means systematically studying an existing system to understand how it works.

We will:

- Examine available open-source implementations.
- Study algorithms and architectures.
- Run benchmark tests.
- Analyse observable behaviour of commercial competitors.
- Investigate published academic techniques.
- Adapt reusable licensed code.
- Independently implement missing functionality.

Record the origin, version and licence of every incorporated dependency.

Do not assume publicly visible source code is automatically licensed for commercial redistribution.

## 8. Engineering principles

1. Prioritise working demonstrations over speculative features.
2. Reuse proven software components when permitted.
3. Keep exercise detection deterministic and measurable where possible.
4. Use AI for interpretation, conversation and personalisation.
5. Minimise end-to-end feedback latency.
6. Avoid requiring the phone screen during workouts.
7. Optimise for existing gym environments and ordinary mirrors.
8. Keep the system modular and hardware-extensible.
9. Validate coaching feedback before relying on it for demanding lifts.
10. Store exercise footage only when needed and with appropriate user consent; account for bystanders in shared gyms.

## 9. Immediate development assignment

Begin by investigating Meta's official iOS SDK and the two open-source gym-coaching repositories.

Determine:

- Which components are already functional.
- Which components can legally be reused.
- Whether AI Gym Coach's native iOS implementation can accept an external video stream.
- Whether its exercise engine can process reflected body landmarks.
- How to connect Meta's camera-streaming sample to an existing pose-estimation engine.
- How to deliver low-latency spoken feedback through the glasses.
- Which components require new implementation.

Then establish the new repository, create the architecture, and implement the smallest working vertical slice.

**First milestone:**

A user wears Ray-Ban Meta Gen 1 glasses, faces a gym mirror, performs ten dumbbell curls, and hears the AI count repetitions and provide useful corrections through the glasses without touching the phone.

## 10. Project definition of success

The product succeeds when the glasses enable a user to experience a continuous, responsive, knowledgeable personal trainer that observes their actual workout and communicates naturally while they exercise.

The long-term goal is a gym companion that understands not only what exercise the person is performing, but also how well they are performing it, how their performance is changing, and what they should do next.

**Begin implementation from Phase 0. Do not rebuild functionality that can be responsibly reused from existing implementations.**
