# Fixed-camera person and knife detection with hand-held possession alerts

This undergraduate capstone at Yeungnam University studies two connected tasks on existing fixed CCTV recordings. **A** detects people and knives. **B** uses person–knife association and temporal confirmation to flag observable hand-held possession. The camera looks diagonally downward from approximately 4–5 m above the floor. That number describes mounting height.

Stationary subjects, moving subjects and subjects with a knife in an outstretched hand are inside the scope. Knives on the floor, on a table, or tucked into a waistband or pocket retain their object labels. The event label covers observable hand-held possession, and ambiguous, unobservable footage is handled according to rules set before evaluation. The system flags evidence for human review.

We compare whole-frame detection with a selected input change, then isolate the effect of the alert decision on identical detections. We report object detection, association, event-level alerts and runtime separately. The engineering targets are at least 90% event recall within two seconds, at least 90% alert precision, and sustained 1× processing at the chosen sampling cadence. A recorded demonstration illustrates what the system actually outputs. Runtime claims require paced measurements on the named hardware.

[Study scope and claims](project-plan.md) · [Architecture](architecture.md) · [Evaluation protocol](controlled-experiment-protocol.md) · [Results and limitations](verification.md)

Original or restricted recordings, private labels, participant details and sensitive evidence stay in authorized storage. Dataset permissions, recording groups and hashes are recorded when available. Previous P430 and Orin results remain available with their original scope in the [development log](development-log.md) and [reports](../reports/).
