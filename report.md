# Mini-Pipeline: (synthetische) Krebsregistermeldung – Parsing & Quality Checks

## Ziel
Prototyp für Datenaufbereitung: unstrukturierter Text → strukturierte Felder, inkl. Validierung, Metriken und Visualisierung.

## Setup
- Python + pandas + matplotlib
- Daten sind **synthetisch** (keine echten Patientendaten)

## Outputs
- synthetic_cases.csv (Ground Truth + Text)
- incoming_texts.csv (nur Texte)
- extracted.csv (extrahierte Felder)
- metrics.csv (Qualitätsmetriken)
- plots/accuracy_by_field.png
- plots/missing_rate_by_field.png
- examples_missing_source.csv

## Ergebnisse (Metriken)

| field          |   total |   missing |   missing_rate |   accuracy |
|:---------------|--------:|----------:|---------------:|-----------:|
| diagnosis_date |     250 |         0 |          0     |      1     |
| icd10          |     250 |         0 |          0     |      1     |
| stage          |     250 |         0 |          0     |      1     |
| therapy        |     250 |         0 |          0     |      1     |
| source         |     250 |         8 |          0.032 |      0.968 |
| tumor_site     |     250 |         0 |          0     |      1     |

## Beobachtungen / Next Steps
- Fehlende Felder (z.B. Source) können durch robustere Patterns/Normalizer reduziert werden.
- Als nächster Schritt: ML/LLM-Ansatz mit Human-in-the-loop + weiterhin Quality Gates.
