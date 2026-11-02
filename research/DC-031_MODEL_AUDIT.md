# DC-031 — read-only model-candidate audit

Primary sources inspected during the five-video curation pilot. No candidate code executed, weights/data downloaded, terms accepted, provider selected or cloud resources launched.

## FitCoach / Stream-VLM

[Official README](https://github.com/Qualcomm-AI-research/FitCoach/blob/main/README.md) describes a CUDA/Docker evaluation route, recommends at least48GB GPU VRAM and32GB RAM, and requires LLaMA2-7B, its released Stream-VLM weights and EfficientNet3D-CNN video features. The optional LLM-Accuracy evaluator separately requires LLaMA3-70B; it is not the coaching runtime. Its stock evaluation is organized around QEVD annotations and precomputed features, so our arbitrary Instagram MP4s are not drop-in test inputs. The [v1.0 release](https://github.com/Qualcomm-AI-research/FitCoach/releases/tag/v1.0) lists checkpoint assets; links/availability do not establish successful acquisition or suitable downstream terms. No Mac/Pi runtime equivalence or latency is measured here.

[Repository LICENSE.txt](https://github.com/Qualcomm-AI-research/FitCoach/blob/main/LICENSE.txt) permits source/binary redistribution subject to notices and other stated conditions, and does not grant patent rights. This code license is not evidence that all checkpoints, base models or datasets have the same terms. The README's old directory sketch mentions a software-evaluation licence; reconcile actual assets and notices before adopting a checkpoint.

## BioCoach

[Official repository](https://github.com/VILab-Drexel/Biocoach) specifies Python3.10/PyTorch2.5.1/CUDA12.1 in its documented setup. It needs FitCoach's LLaMA2/Stream-VLM base and EfficientNet features, plus SHAPY morphometrics, HSMR/SKEL reconstructions and reference assets. These do not match the current MediaPipe landmark interface. The [evaluation config](https://raw.githubusercontent.com/VILab-Drexel/Biocoach/main/configs/biocoach_qevd_eval.yaml) uses3s temporal context, skeleton input at30fps and feature frequency4, with separate cross-attention weights. Fit-coach cross-attention is linked; bio-fit-coach-specific weights remain marked coming soon. No BioCoach licence was displayed in the inspected repository root; this is an unresolved audit item, not proof no licence exists anywhere. Permissions for linked body assets/checkpoints remain unresolved. No GPU memory minimum or Pi support is established by this inspection.

## Dataset and base-model boundaries

The official [Qualcomm research data agreement](https://www.qualcomm.com/content/dam/qcomm-martech/dm-assets/documents/Dataset-Research-License-Feb-25-2025.pdf) limits its grant to internal non-profit research, restricts third-party redistribution and combining the licensed data with third-party-owned data, and defines commercial use broadly, including third-party benefit without payment. Treat it as a blocker for combining QEVD and Instagram training data or assuming product-use rights; seek suitable permission and review before that route. This is an operational admission decision, not legal advice.

[LLaMA2's official model licence](https://huggingface.co/meta-llama/Llama-2-7b-hf/blob/main/LICENSE.txt) is a separate community agreement, not inherited from FitCoach's source licence. No acceptance or weight download occurred.

## Decision

Both are candidates for an offline teacher comparison only after checkpoint/base/asset rights, preprocessing, resource footprint and a bounded benchmark are resolved. Neither is a selected production model or a ready phone/Pi deployment. For now finish local coaching-data curation, retain one instructor group, withhold fine-tuning and avoid another template-only iteration. The five videos do not establish new visual-grounding performance.
