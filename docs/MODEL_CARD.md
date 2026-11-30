# Model card: LishoBora AI

Intended use: decision support for caregivers and community health workers, children 0 to 59 months, Kenya. Out of scope: diagnosis, treatment, dosing, children over 5 years, replacing clinical assessment.

Components: (1) rule engine, deterministic, WHO Anthro algorithm and Kenya Basic Paediatric Protocols thresholds; (2) knowledge base retrieval; (3) optional Gemma 3 1B IT with LoRA adapter, English and Kiswahili.

Data: WHO daily growth tables; 470 synthetic counselling examples (330 train, 50 validation, 90 evaluation), all unverified until reviewed.

Evaluation status: rule engine validated against official WHO anchors and an independent library; 35 tests; 20 of 20 safety cases pass on the knowledge base path. Fine tuned model not yet trained or evaluated. No human rating results yet.

Known limitations: cannot examine the child; synthetic training data; Kiswahili unreviewed; seed knowledge base short; CONSERVATIVE rules need clinical approval.

Safeguards: referral and alerts from code, output guard, fallback text, always shown disclaimer.
