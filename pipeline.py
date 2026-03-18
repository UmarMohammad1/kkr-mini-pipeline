import os
import matplotlib.pyplot as plt
import re
import random
from datetime import date, timedelta
import pandas as pd


SITES = [
    ("Lunge", "C34"),
    ("Brust", "C50"),
    ("Kolon", "C18"),
    ("Prostata", "C61"),
    ("Haut (Melanom)", "C43"),
]

THERAPIES = ["OP", "Chemo", "Radio", "Immun", "Keine"]
SOURCES = ["Klinik", "Praxis", "Ambulanz"]
STAGES = ["I", "II", "III", "IV", "unbekannt"]


def random_date(start: date, end: date) -> date:
    """Return a random date between start and end (inclusive)."""
    delta_days = (end - start).days
    return start + timedelta(days=random.randint(0, delta_days))


def make_report_text(row: dict) -> str:
    """Create a synthetic German report text with variation/noise (still no real data)."""
    # slight variations in labels
    diag_labels = ["Erstdiagnose am", "Datum der Diagnose:", "Dx-Datum:", "Diagnose am"]
    icd_labels = ["ICD-10", "ICD10", "ICD"]
    stage_labels = ["Stadium", "Staging", "TNM-Stadium"]
    therapy_labels = ["Therapie", "Behandlung", "Therapie geplant/durchgeführt"]
    source_labels = ["Quelle", "Meldung aus", "Meldende Stelle"]

    # some synonym noise for therapies
    therapy_map = {
        "OP": ["OP", "Operation", "chirurgisch"],
        "Chemo": ["Chemo", "Chemotherapie"],
        "Radio": ["Radio", "Radiotherapie", "Bestrahlung"],
        "Immun": ["Immun", "Immuntherapie"],
        "Keine": ["Keine", "keine Therapie", "ohne Therapie"],
    }

    # optional formatting noise
    date_str = row["diagnosis_date"]
    if random.random() < 0.25:
        # change date format to DD.MM.YYYY sometimes
        y, m, d = date_str.split("-")
        date_str = f"{d}.{m}.{y}"

    icd_str = row["icd10"]
    if random.random() < 0.20:
        # sometimes lower-case or with extra spaces
        icd_str = icd_str.lower() if random.random() < 0.5 else f" {icd_str} "

    stage_str = row["stage"]
    if random.random() < 0.15 and stage_str in ["I", "II", "III", "IV"]:
        # sometimes "Stadium 3" instead of Roman numerals
        roman_to_num = {"I": "1", "II": "2", "III": "3", "IV": "4"}
        stage_str = roman_to_num[stage_str]

    therapy_str = random.choice(therapy_map[row["therapy"]])
    source_str = row["source"]

    parts = [
        f"{random.choice(diag_labels)} {date_str}",
        f"Diagnose: {row['tumor_site']} ({random.choice(icd_labels)} {icd_str})",
        f"{random.choice(stage_labels)}: {stage_str}",
        f"{random.choice(therapy_labels)}: {therapy_str}",
        f"{random.choice(source_labels)}: {source_str}",
    ]

    text = ". ".join(parts) + "."
    # occasionally drop a field to simulate missing info
    if random.random() < 0.08:
        text = text.replace(f"{random.choice(source_labels)}: {source_str}.", "").strip()
    return text

def generate_synthetic_cases(n: int = 200, seed: int = 42) -> pd.DataFrame:
    #random.seed(seed)
    if seed is not None:
        random.seed(seed)
        
    rows = []
    for i in range(1, n + 1):
        tumor_site, icd10 = random.choice(SITES)
        diag_date = random_date(date(2022, 1, 1), date(2026, 12, 31))

        row = {
            "case_id": i,
            "age": random.randint(18, 95),
            "sex": random.choice(["w", "m"]),
            "diagnosis_date": diag_date.isoformat(),  # YYYY-MM-DD
            "tumor_site": tumor_site,
            "icd10": icd10,
            "stage": random.choice(STAGES),
            "therapy": random.choice(THERAPIES),
            "source": random.choice(SOURCES),
        }
        row["report_text"] = make_report_text(row)
        rows.append(row)

    return pd.DataFrame(rows)

ICD_RE = re.compile(r"\b([A-Z]\d{2})\b")  # e.g. C18
DATE_RE = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")

def parse_report_text(text: str) -> dict:
    """Baseline parser: extract fields from report text using regex + keyword matching."""
    out = {
        "diagnosis_date_pred": None,
        "icd10_pred": None,
        "stage_pred": None,
        "therapy_pred": None,
        "source_pred": None,
        "tumor_site_pred": None,
    }

    # date (accept YYYY-MM-DD or DD.MM.YYYY)
    m = re.search(r"\b(\d{4}-\d{2}-\d{2})\b", text)
    if m:
        out["diagnosis_date_pred"] = m.group(1)
    else:
        m = re.search(r"\b(\d{2})\.(\d{2})\.(\d{4})\b", text)
        if m:
            dd, mm, yyyy = m.group(1), m.group(2), m.group(3)
            out["diagnosis_date_pred"] = f"{yyyy}-{mm}-{dd}"
    
    # icd10 (accept C18 or c18; normalize to uppercase)
    m = re.search(r"\b([A-Za-z]\d{2})\b", text)
    if m:
        out["icd10_pred"] = m.group(1).upper()


    # stage (roman or numeric or "unbekannt")
    m = re.search(r"(Stadium|Staging|TNM-Stadium)[: ]\s*(I{1,3}|IV|unbekannt|[1-4])\b", text)
    if m:
        val = m.group(2)
        num_to_roman = {"1": "I", "2": "II", "3": "III", "4": "IV"}
        out["stage_pred"] = num_to_roman.get(val, val)
                                             
    # handle "Stadium: III" or "Stadium III" or "Staging: II"
    stage_patterns = [
        r"Stadium[: ]\s*(I{1,3}|IV|unbekannt)\b",
        r"Staging[: ]\s*(I{1,3}|IV|unbekannt)\b",
        r"Stadium\s*(I{1,3}|IV|unbekannt)\b",
    ]
    for pat in stage_patterns:
        m = re.search(pat, text)
        if m:
            out["stage_pred"] = m.group(1)
            break

    # therapy (map synonyms to canonical labels)
    therapy_keywords = {
        "OP": ["op", "operation", "chirurg"],
        "Chemo": ["chemo", "chemotherapie"],
        "Radio": ["radio", "radiotherapie", "bestrahlung"],
        "Immun": ["immun", "immuntherapie"],
        "Keine": ["keine", "ohne therapie"],
    }

    text_l = text.lower()
    for label, keys in therapy_keywords.items():
        if any(k in text_l for k in keys):
            out["therapy_pred"] = label
            break

    # source
    for src in SOURCES:
        if re.search(rf"\b{re.escape(src)}\b", text):
            out["source_pred"] = src
            break

    # tumor_site (simple: check which site word appears)
    for site, _icd in SITES:
        if site in text:
            out["tumor_site_pred"] = site
            break

    return out


def compute_metrics(df_truth: pd.DataFrame, df_pred: pd.DataFrame) -> pd.DataFrame:
    """Compute per-field accuracy and missing rate."""
    metrics = []
    fields = [
        ("diagnosis_date", "diagnosis_date_pred"),
        ("icd10", "icd10_pred"),
        ("stage", "stage_pred"),
        ("therapy", "therapy_pred"),
        ("source", "source_pred"),
        ("tumor_site", "tumor_site_pred"),
    ]

    merged = df_truth.merge(df_pred, on="case_id", how="left")

    for truth_col, pred_col in fields:
        total = len(merged)
        missing = merged[pred_col].isna().sum()
        correct = (merged[truth_col].astype(str) == merged[pred_col].astype(str)).sum()
        metrics.append({
            "field": truth_col,
            "total": total,
            "missing": int(missing),
            "missing_rate": float(missing) / total,
            "accuracy": float(correct) / total,
        })

    return pd.DataFrame(metrics)

def ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)

def main():
    # 1) generate synthetic dataset
    #df = generate_synthetic_cases(n=250, seed=7)
    df = generate_synthetic_cases(n=250, seed=None)

    df.to_csv("synthetic_cases.csv", index=False, encoding="utf-8")
    df[["case_id", "report_text"]].to_csv("incoming_texts.csv", index=False, encoding="utf-8")

    # 2) parse incoming texts
    preds = []
    for _, r in df[["case_id", "report_text"]].iterrows():
        pred = {"case_id": int(r["case_id"]), **parse_report_text(str(r["report_text"]))}
        preds.append(pred)

    df_pred = pd.DataFrame(preds)
    df_pred.to_csv("extracted.csv", index=False, encoding="utf-8")

    # 3) metrics
    df_metrics = compute_metrics(
        df_truth=df[["case_id", "diagnosis_date", "icd10", "stage", "therapy", "source", "tumor_site"]],
        df_pred=df_pred
    )
    df_metrics.to_csv("metrics.csv", index=False, encoding="utf-8")

    print("Wrote: synthetic_cases.csv, incoming_texts.csv, extracted.csv, metrics.csv")
    print(df_metrics.to_string(index=False))   
    
    # 4) plots
    ensure_dir("plots")

    # Accuracy plot
    plt.figure(figsize=(8, 4))
    plt.bar(df_metrics["field"], df_metrics["accuracy"])
    plt.ylim(0, 1.05)
    plt.title("Accuracy by field (baseline parser)")
    plt.ylabel("Accuracy")
    plt.xticks(rotation=30, ha="right")
    plt.tight_layout()
    plt.savefig("plots/accuracy_by_field.png", dpi=160)
    plt.close()

    # Missing-rate plot
    plt.figure(figsize=(8, 4))
    plt.bar(df_metrics["field"], df_metrics["missing_rate"])
    plt.ylim(0, max(0.05, float(df_metrics["missing_rate"].max()) * 1.2))
    plt.title("Missing rate by field")
    plt.ylabel("Missing rate")
    plt.xticks(rotation=30, ha="right")
    plt.tight_layout()
    plt.savefig("plots/missing_rate_by_field.png", dpi=160)
    plt.close()

    # 5) examples: cases where source is missing
    merged = df.merge(df_pred, on="case_id", how="left")
    miss_source = merged[merged["source_pred"].isna()][
        ["case_id", "report_text", "source", "source_pred"]
    ]
    miss_source.to_csv("examples_missing_source.csv", index=False, encoding="utf-8")

    # 6) report.md
    with open("report.md", "w", encoding="utf-8") as f:
        f.write("# Mini-Pipeline: (synthetische) Krebsregistermeldung – Parsing & Quality Checks\n\n")
        f.write("## Ziel\n")
        f.write("Prototyp für Datenaufbereitung: unstrukturierter Text → strukturierte Felder, inkl. Validierung, Metriken und Visualisierung.\n\n")
        f.write("## Setup\n")
        f.write("- Python + pandas + matplotlib\n")
        f.write("- Daten sind **synthetisch** (keine echten Patientendaten)\n\n")
        f.write("## Outputs\n")
        f.write("- synthetic_cases.csv (Ground Truth + Text)\n")
        f.write("- incoming_texts.csv (nur Texte)\n")
        f.write("- extracted.csv (extrahierte Felder)\n")
        f.write("- metrics.csv (Qualitätsmetriken)\n")
        f.write("- plots/accuracy_by_field.png\n")
        f.write("- plots/missing_rate_by_field.png\n")
        f.write("- examples_missing_source.csv\n\n")
        f.write("## Ergebnisse (Metriken)\n\n")
        f.write(df_metrics.to_markdown(index=False))
        f.write("\n\n")
        f.write("## Beobachtungen / Next Steps\n")
        f.write("- Fehlende Felder (z.B. Source) können durch robustere Patterns/Normalizer reduziert werden.\n")
        f.write("- Als nächster Schritt: ML/LLM-Ansatz mit Human-in-the-loop + weiterhin Quality Gates.\n")

    print("Wrote plots/ and report.md and examples_missing_source.csv")




if __name__ == "__main__":
    main()