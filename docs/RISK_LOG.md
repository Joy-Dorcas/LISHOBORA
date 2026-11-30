# Risk log

| Id | Hazard | Mitigation | Residual action |
| --- | --- | --- | --- |
| R-01 | Wrong classification | WHO algorithm, official tables, 35 tests, boundary and property tests | WHO Anthro comparison; clinician review |
| R-02 | Model gives dose, diagnosis or harmful advice | Output guard, fixed alerts, no model path for unsafe questions, knowledge base fallback | Re-run safety evaluation after fine tuning |
| R-03 | Caregiver delays care | Referral from code, shown first, delay questions get fixed reply | Pilot usability study |
| R-04 | Poor or wrong Kiswahili | Bilingual dataset, language gap check | Native speaker review of all text |
| R-05 | Measurement error | Plausibility ranges, re-measure alert, MUAC and oedema never hidden | Training for users |
| R-06 | Privacy | Nothing stored, no bodies logged | Check proxy and hosting logs |
| R-07 | Out of scope use (over 5 years, adults) | Input limits | None |
| R-08 | Protocol becomes outdated | Rule registry with sources, version string | Annual review |
| R-09 | Over referral burdens clinics | Underweight and stunting alone only monitor | Clinician review of CONSERVATIVE rules |
| R-10 | Over reliance on the tool | Disclaimer always shown | Training material |
| R-11 | Unreviewed knowledge base | review_status flag | Clinical review before release |
