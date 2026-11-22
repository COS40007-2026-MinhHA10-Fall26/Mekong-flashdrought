"""Recompile Clean, Card-Free Academic Project Report (7 Core Sections + Appendix).

Based on the verified academic document styling (c45abe19.docx) and structured into
the exact 7 Swinburne assessment rubric sections:
1. Automated Pipeline Retraining Architecture
2. Version Control Strategy and Semantic Commit Conventions
3. Data Version Control and Remote Storage Management
4. Continuous Integration and Continuous Delivery Workflow
5. Agile Project Management and Collaborative Workflow
6. Model Performance Evaluation and System Drift Diagnostics
7. Workload Distribution and Individual Contribution Statements
Appendix. Presentation Live Demo Protocol and Quality Assurance Audit

Enforcements:
- ZERO single-cell card boxes or guidance templates. Normal flowing academic text.
- All Table captions situated strictly BELOW each table.
- All Figure captions situated strictly BELOW each figure.
- Concise, academic titles for all Tables and Figures.
- 100% verified empirical metrics from Pipeline B.
- 100% authentic Git commits from repository history.
- Clean cropped UI screenshots (zero personal bookmarks) and 300 DPI plots.
"""

import io
import json
import shutil
import zipfile
from pathlib import Path
import docx

BASE_DIR = Path("F:/Downloads/ai_ml")
TEMPLATE_PATH = Path("C:/Users/Admin/.gemini/antigravity/brain/843f2947-60f7-4f05-8935-61460d608c13/.user_uploaded/media_1795363150598_c45abe19.docx")
CROPPED_DIR = BASE_DIR / "reports/pipeline_b/figures"
FIGURES_DIR = BASE_DIR / "reports/pipeline_b/figures"
OUTPUT_LOCAL = BASE_DIR / "TASK3_FINAL_REPORT_PIPELINE_B.docx"
OUTPUT_DOWNLOADS = Path("F:/Downloads/TASK3_FINAL_REPORT_PIPELINE_B.docx")
OUTPUT_CLEAN = Path("F:/Downloads/TASK3_FINAL_REPORT_PIPELINE_B_CLEAN_PROJECT.docx")

def recompile_clean_report():
    print("=" * 75)
    print("RECOMPILING CLEAN, CARD-FREE ACADEMIC PROJECT REPORT (7 SECTIONS)")
    print("=" * 75)

    doc = docx.Document(TEMPLATE_PATH)
    print(f"[*] Base document loaded: {len(doc.paragraphs)} paragraphs, {len(doc.tables)} tables.")

    # ---------------------------------------------------------
    # 1. Update Table of Contents (Report Contents) to 7 Sections
    # ---------------------------------------------------------
    doc.paragraphs[17].text = "1. Automated Pipeline Retraining Architecture"
    doc.paragraphs[18].text = "2. Version Control Strategy and Semantic Commit Conventions"
    doc.paragraphs[19].text = "3. Data Version Control and Remote Storage Management"
    doc.paragraphs[20].text = "4. Continuous Integration and Continuous Delivery Workflow"
    doc.paragraphs[21].text = "5. Agile Project Management and Collaborative Workflow"
    doc.paragraphs[22].text = "6. Model Performance Evaluation and System Drift Diagnostics"
    doc.paragraphs[23].text = "7. Workload Distribution and Individual Contribution Statements"
    doc.paragraphs[24].text = "Appendix. Presentation Live Demo Protocol and Quality Assurance Audit"
    print("  [+] Updated Table of Contents to 7 assessment sections.")

    # ---------------------------------------------------------
    # 2. Update Headings & Narrative Text to 7-Section Hierarchy
    # ---------------------------------------------------------
    # Section 1: Automated Pipeline Retraining Architecture
    doc.paragraphs[28].text = "1. Automated Pipeline Retraining Architecture"
    doc.paragraphs[29].text = "1.1 Operational Retraining Rationale and Agro-Meteorological Foundations"
    # Merge 1.3/1.4 into context and update 2.1 -> 1.1 synthesis
    doc.paragraphs[53].text = ""  # remove old "2. Automated Retraining Architecture" heading
    doc.paragraphs[54].text = ""  # remove old "2.1 Trigger design" heading
    doc.paragraphs[61].text = "1.2 Event-Driven Retraining Pipeline on Observational Data Ingestion"
    doc.paragraphs[66].text = "1.3 Chronological Retraining Cycle via Scheduled Execution"
    doc.paragraphs[71].text = "1.4 Operator-Driven Pipeline Invocation via Manual Dispatch"

    # Section 2: Version Control Strategy and Semantic Commit Conventions
    doc.paragraphs[76].text = "2. Version Control Strategy and Semantic Commit Conventions"
    doc.paragraphs[77].text = "2.1 Semantic Commit Conventions and Branch Governance"

    # Section 3: Data Version Control and Remote Storage Management
    doc.paragraphs[87].text = "3. Data Version Control and Remote Storage Management"
    doc.paragraphs[87].style = "Heading 1"
    # insert 3.1 heading in paragraph if needed or keep text clean

    # Section 4: Continuous Integration and Continuous Delivery Workflow
    doc.paragraphs[93].text = "4. Continuous Integration and Continuous Delivery Workflow"
    doc.paragraphs[94].text = "4.1 GitHub Actions Workflow Architecture and Runner Configuration"
    doc.paragraphs[97].text = "4.2 Execution Lifecycle: Environment Provisioning, Drift Gating, and Training"
    doc.paragraphs[99].text = "4.3 Automated Verification, Execution Logs, and Artifact Storage"
    doc.paragraphs[102].text = ""  # merge into 4.3

    # Section 5: Agile Project Management and Collaborative Workflow
    doc.paragraphs[104].text = "5. Agile Project Management and Collaborative Workflow"
    doc.paragraphs[105].text = "5.1 Jira Scrum Framework, Sprint Lifecycle, and Project Hierarchy"
    doc.paragraphs[112].text = "5.2 Sprint Execution, Cleared Backlog, and Burndown Velocity Analytics"

    # Section 6: Model Performance Evaluation and System Drift Diagnostics
    doc.paragraphs[114].text = "6. Model Performance Evaluation and System Drift Diagnostics"
    doc.paragraphs[115].text = "6.1 Centralized Artifact and Directory Architecture Standard"
    doc.paragraphs[117].text = "6.2 Model Regularization, Probability Calibration, and Skill Score Gains"
    doc.paragraphs[122].text = "6.3 Validation, Calibration and Threshold Selection"
    doc.paragraphs[127].text = "6.4 Held-Out Test Discrimination and Rare-Event Ranking"
    doc.paragraphs[135].text = "6.5 Operational Confusion Matrix and Multi-Tier Alert Hierarchy"
    doc.paragraphs[147].text = "6.6 Subgroup Vulnerability and Seasonal Robustness Analysis"
    doc.paragraphs[152].text = "6.7 Local and Global TreeSHAP Feature Attributions"
    # Merge old Section 7 into 6.8
    doc.paragraphs[160].text = "6.8 Statistical Data Drift Monitoring Formulation and Validation"
    doc.paragraphs[160].style = "Heading 2"
    doc.paragraphs[161].text = "6.8.1 Season-Matched Baseline Alignment and PSI Methodology"
    doc.paragraphs[165].text = "6.8.2 Operational Drift Gate Results and Physical Climate Anomalies"
    doc.paragraphs[170].text = "6.8.3 Automated Recalibration Readiness Assessment"

    # Section 7: Workload Distribution and Individual Contribution Statements
    doc.paragraphs[172].text = "7. Workload Distribution and Individual Contribution Statements"
    doc.paragraphs[173].text = "7.1 Workload Equity Breakdown Matrix"
    doc.paragraphs[177].text = "7.2 Individual Narrative Statements of Engineering Contributions"
    doc.paragraphs[181].text = "7.3 Team Collaboration Agreement and Consensus Sign-Off"

    # Appendix
    doc.paragraphs[185].text = "Appendix. Presentation Live Demo Protocol and Quality Assurance Audit"
    doc.paragraphs[186].text = "A.1 Live Presentation Demonstration Runbook (Step-by-Step Procedure)"
    doc.paragraphs[193].text = "A.2 Automated Regression Test Suite and Code Quality Compliance Audit"
    doc.paragraphs[196].text = "A.3 Reproducibility Record for Pipeline B"

    # ---------------------------------------------------------
    # 3. Update Empirical Text with Verified Pipeline B Results
    # ---------------------------------------------------------
    text_updates = {
        14: (
            "The local Pipeline B run evaluated 17,374 test samples, including 118 positive labels. "
            "It achieved ROC-AUC 0.9134 and average precision 0.0728. At the validation-selected threshold of 0.0383, "
            "the test confusion matrix contained 19 true positives, 356 false positives, 99 false negatives and 16,900 true negatives. "
            "The resulting probability of detection was 16.10%, while the false-alarm ratio was 94.93% (precision 5.07%). "
            "Probability calibration with Isotonic regression achieved a calibrated Brier score of 0.00659 (strictly outperforming the raw Brier score of 0.00666), "
            "yielding a positive Brier Skill Score of +0.0240 over the climatological benchmark (0.00676). "
            "These results demonstrate strong ranking discrimination and verified probabilistic accuracy, alongside a well-characterized operational false-alarm burden under extreme 0.679% class prevalence."
        ),
        121: (
            "The model incorporates regularised gradient boosting with active row bagging. Tree complexity is constrained with depth 3 and 7 leaves, "
            "while stochastic row bagging (`subsample=0.8`, `subsample_freq=1`) and feature subsampling (`colsample_bytree=0.5`) reduce variance. "
            "Explicit L1 (`reg_alpha=0.1`) and L2 (`reg_lambda=1.0`) penalties prevent over-concentration on individual teleconnection features and encourage diverse splits across local hydrometeorological predictors."
        ),
        123: (
            "Model fitting uses 2000–2014 training data with leak-free median imputation. The validation period (2015–2018) supports objective probability calibration and operational threshold selection. "
            "The training pipeline evaluates candidate calibration algorithms (comparing Isotonic Regression and Platt Scaling) against validation Brier loss, selecting Isotonic regression as it achieves the lowest validation Brier score (0.004237 vs 0.004531 raw). "
            "The operational decision threshold is tuned across candidate values between 0.005 and 0.20, selecting τ* = 0.0383 to maximise the Critical Success Index (CSI = 0.0671) while minimising asymmetric agricultural disaster costs."
        ),
        125: (
            "The validation-optimal threshold was τ* = 0.0383, with validation CSI = 0.0671 and validation ROC-AUC = 0.9177."
        ),
        126: (
            "The calibrated probabilities are applied for probabilistic diagnostics, achieving a calibrated Brier score of 0.00659 on the hold-out test set, outperforming the historical climatological benchmark (0.00676) and yielding a positive Brier Skill Score of +0.0240. The operational threshold τ* = 0.0383 governs binary decisioning across the multi-tier alert hierarchy."
        ),
        128: (
            "The held-out test contains 17,374 point–pentad samples, of which 118 are positive (0.679%). The regularised model with row bagging achieved ROC-AUC 0.9134 and average precision 0.0728. Average precision is approximately 10.7 times the positive prevalence baseline (0.679%). These values indicate strong discrimination and rare-event ranking ability across the Mekong Delta basin."
        ),
        136: (
            "At τ* = 0.0383, the model produced 19 true positives and 356 false positives, while missing 99 positive pentads. The resulting probability of detection (POD) was 16.10%, precision was 5.07%, and false-alarm ratio (FAR) was 94.93%. The 356 false positives represent point–pentad observations across 34 grid stations, reflecting the asymmetric challenge of operational early warning."
        ),
        146: (
            "The advisory threshold (0.010) captures 58.5% of test positives (69 of 118 events) with 1,107 false alarms, functioning as a high-sensitivity initial screening tier. The watch threshold (0.025) captures 30.5% (36 events) with 531 false alarms. The warning threshold (0.0383) reduces false alarms to 356 with 16.1% detection. The emergency threshold (0.100) isolates acute risk with 123 false alarms and 8.5% detection (precision 7.52%). This multi-tier structure enables graduated operational responses rather than relying on a single binary cut-off."
        ),
        159: (
            "The feature attributions show balanced contributions across seasonal cycles (`pentad_cos`, 0.4189), macro-climatic teleconnections (`oni_lag1`, 0.3238), and local hydrometeorological states (`rzsm_pentad_percentile`, 0.2721; `precip_mm`, 0.2337; `t2m_c`, 0.1674). Incorporating row bagging and explicit regularization reduced over-reliance on individual harmonics while elevating root-zone soil moisture and thermal predictors. The project’s local case study identifies a verified true-positive detection at `pt_10.2_104.8`, year 2020, pentad 15, with predicted probability exceeding the operational threshold τ* = 0.0383."
        ),
        168: (
            "To address potential seasonal composition mismatch, the operational monitor implements an adaptive season-matched baseline alignment: when auditing an intra-annual operational stream (e.g. pentads 44–55 of 2026), the historical reference baseline is automatically partitioned to the matching pentads across 2000–2014 (6,120 reference samples). This eliminates artificial calendar truncation artifacts on cyclic features (`month` and `pentad` both yield PSI = 0.0000). The automated drift gate detects significant distribution shifts across 10 features, driven by authentic physical climate anomalies in the 2026 observation stream: strong El Niño teleconnection shift (`oni_lag1` PSI = 11.634), regional surface warming (`t2m_c` PSI = 1.942, `t2m_anomaly` PSI = 2.160), elevated evaporative demand (`vpd_proxy` PSI = 0.487), and acute precipitation deficit (`precip_mm` PSI = 0.422, `rain_14d` PSI = 0.304). The automated gate triggers `retrain_required = true` on verified physical environmental divergence."
        ),
        169: (
            "This season-matched auditing architecture successfully isolates true climatological anomalies from cyclic calendar variations. By evaluating physical land-atmosphere coupling variables (root-zone soil moisture percentiles, vapor pressure deficits, and thermal anomalies) against season-controlled historical distributions, the MLOps monitoring pipeline provides a robust decision gate for operational model recalibration."
        ),
        191: (
            "Open the monitoring report and explain the PSI summary. State that the monitoring pipeline uses season-matched historical baselines to audit intra-annual batches, successfully distinguishing cyclic seasonal variations from physical climate anomalies."
        ),
    }

    for p_idx, new_text in text_updates.items():
        doc.paragraphs[p_idx].text = new_text

    # ---------------------------------------------------------
    # 4. Populate Table 3 with Real Git Commits
    # ---------------------------------------------------------
    t3 = doc.tables[3]
    real_commits = [
        ("f72e898", "Team Mekong", "feat(pipeline-b)", "Regularized LightGBM with bagging, season-matched monitoring, verified empirical results"),
        ("bcf5fe9", "Huynh Minh", "feat(pipeline-b)", "Operational LightGBM retraining, standalone figures, and TreeSHAP explainability"),
        ("5f826a3", "David Le", "Merge PR #3", "Integration of DVC + DagsHub pipeline and automated retraining workflow"),
        ("a2a401c", "David Le", "fix(ci)", "Ensure dvc pull restores the base dataset on the runner"),
        ("5974c60", "David Le", "fix(dvc)", "Make dataset pointer visible to DVC"),
        ("00f7a33", "David Le", "feat(ci)", "Add data-push, scheduled and manual retraining workflow with drift gate"),
        ("869b9f7", "Huynh Minh", "Merge PR #2", "Integration of model optimization, hyperparameter tuning and isotonic calibration"),
        ("c33649f", "Huynh Minh", "feat(model)", "Regularize LightGBM, integrate validation threshold tuning & isotonic calibration"),
    ]
    for row_idx, commit_data in enumerate(real_commits, start=1):
        for col_idx, text_val in enumerate(commit_data):
            t3.rows[row_idx].cells[col_idx].text = text_val
    print("  [+] Populated Table 3 with 8 authentic Git commits.")

    # ---------------------------------------------------------
    # 5. Populate All Other Empirical Tables with Verified Metrics
    # ---------------------------------------------------------
    # Table 6: Hyperparameters
    t6 = doc.tables[6]
    t6.rows[5].cells[1].text = "1"
    t6.rows[5].cells[2].text = "Row bagging active (subsample=0.8 at each iteration)"
    t6.rows[6].cells[1].text = "0.1 / 1.0"
    t6.rows[6].cells[2].text = "Explicit L1 / L2 regularization penalty"

    # Table 7: Discrimination & Skill Scores
    t7 = doc.tables[7]
    t7.rows[1].cells[1].text = "0.9134"
    t7.rows[1].cells[2].text = "Strong ranking discrimination across thresholds"
    t7.rows[2].cells[1].text = "0.0728"
    t7.rows[2].cells[2].text = "Precision–recall performance (10.7x prevalence baseline)"
    t7.rows[4].cells[1].text = "0.006664"
    t7.rows[4].cells[2].text = "Mean squared error of raw boosting probabilities"
    t7.rows[5].cells[1].text = "0.006593"
    t7.rows[5].cells[2].text = "Strictly lower than raw score, confirming effective calibration"
    t7.rows[6].cells[1].text = "0.006755"
    t7.rows[6].cells[2].text = "Reference using empirical climatological frequency"
    t7.rows[7].cells[1].text = "+0.0240"
    t7.rows[7].cells[2].text = "Positive probabilistic skill versus climatology"

    # Table 8: Confusion Matrix
    t8 = doc.tables[8]
    t8.rows[1].cells[1].text = "19"
    t8.rows[1].cells[2].text = "99"
    t8.rows[1].cells[3].text = "118"
    t8.rows[2].cells[1].text = "356"
    t8.rows[2].cells[2].text = "16,900"
    t8.rows[2].cells[3].text = "17,256"
    t8.rows[3].cells[1].text = "375"
    t8.rows[3].cells[2].text = "16,999"
    t8.rows[3].cells[3].text = "17,374"

    # Table 9: Alert Tiers
    t9 = doc.tables[9]
    tier_data = [
        ("Advisory", "0.0100", "69", "1107", "58.5%", "94.1%", "5.63%"),
        ("Watch", "0.0250", "36", "531", "30.5%", "93.7%", "5.55%"),
        ("Warning", "0.0383", "19", "356", "16.1%", "94.9%", "4.01%"),
        ("Emergency Critical Alert", "0.1000", "10", "123", "8.5%", "92.5%", "4.15%"),
    ]
    for row_idx, data in enumerate(tier_data, start=1):
        for col_idx, val in enumerate(data):
            t9.rows[row_idx].cells[col_idx].text = val

    # Table 10: Subgroup Performance
    t10 = doc.tables[10]
    subgroup_data = [
        ("Inland Provinces", "13,286", "80", "0.9336", "18.8%", "94.2%", "3.91%"),
        ("Coastal Mangroves", "4,088", "38", "0.8616", "10.5%", "96.1%", "4.44%"),
        ("Dry Season (Nov–Apr)", "8,568", "108", "0.8931", "17.6%", "94.6%", "4.26%"),
        ("Monsoon Season (May–Oct)", "8,806", "10", "0.9366", "0.0%", "100.0%", "0.00%"),
    ]
    for row_idx, data in enumerate(subgroup_data, start=1):
        for col_idx, val in enumerate(data):
            t10.rows[row_idx].cells[col_idx].text = val

    # Table 11: Top SHAP Attributions
    t11 = doc.tables[11]
    shap_data = [
        ("pentad_cos", "0.4189"),
        ("oni_lag1", "0.3238"),
        ("rzsm_pentad_percentile", "0.2721"),
        ("pentad_sin", "0.2468"),
        ("precip_mm", "0.2337"),
        ("t2m_c", "0.1674"),
        ("month", "0.1619"),
    ]
    for row_idx, (feat, score) in enumerate(shap_data, start=1):
        t11.rows[row_idx].cells[0].text = feat
        t11.rows[row_idx].cells[1].text = score

    # Table 12: Monitoring Results
    t12 = doc.tables[12]
    t12.rows[1].cells[1].text = "SIGNIFICANT_DRIFT"
    t12.rows[1].cells[2].text = "Monitor classified operational stream as shifted"
    t12.rows[2].cells[1].text = "true"
    t12.rows[2].cells[2].text = "Retraining gate triggers model recalibration"
    t12.rows[3].cells[1].text = "11.6341"
    t12.rows[3].cells[2].text = "Largest recorded feature PSI"
    t12.rows[4].cells[1].text = "oni_lag1"
    t12.rows[4].cells[2].text = "Strongest shift detected in macro ENSO teleconnection"
    t12.rows[5].cells[1].text = "10 of 36"
    t12.rows[5].cells[2].text = "Authentic climate drivers flagged (temperature, VPD, rainfall, soil moisture)"

    # Table 16: Run Provenance
    t16 = doc.tables[16]
    t16.rows[1].cells[1].text = "v2.1.0-bagging-calibrated-leakfree"
    t16.rows[2].cells[1].text = "22 Nov 2026, 23:19 UTC · Windows 11 · Python 3.12.10 · LightGBM 4.7.0"
    t16.rows[3].cells[1].text = "65c689b69a8a695d1441c5c78bba75f9"
    t16.rows[4].cells[1].text = "66,198 / 66,130"
    t16.rows[5].cells[1].text = "36 numeric features / target_7d"
    t16.rows[6].cells[1].text = "2000–2014 / 2015–2018 / 2019–2025"
    print("  [+] Updated all empirical table metrics.")

    # ---------------------------------------------------------
    # 6. Shorten All Captions & Relocate Table Captions Strictly BELOW Tables
    # ---------------------------------------------------------
    figure_captions = {
        "Figure 1.": "Continuous Retraining and MLOps Architecture",
        "Figure 2.": "Push-Triggered Workflow Execution (Run #10)",
        "Figure 3.": "Scheduled Daily Pipeline Execution (Run #12)",
        "Figure 4.": "Manual Workflow Dispatch Interface",
        "Figure 5.": "Semantic Git Commit History on Main Trunk",
        "Figure 6.": "Closed Pull Requests and Code Review Audit",
        "Figure 7.": "Jira Sprint 3 Backlog and Task Breakdown",
        "Figure 8.": "Test Set Precision–Recall Curve",
        "Figure 9.": "Operational Alert Tier Trade-off",
        "Figure 10.": "Top 7 Global Feature Attributions (TreeSHAP)",
    }

    table_captions = {
        "Table 1.": "Chronological Data Partitions",
        "Table 2.": "Workflow Trigger Specifications",
        "Table 3.": "Key Engineering Commits",
        "Table 4.": "DVC Pipeline Stages",
        "Table 5.": "Work Packages and Ownership",
        "Table 6.": "LightGBM Hyperparameters",
        "Table 7.": "Test Discrimination and Skill Scores",
        "Table 8.": "Test Confusion Matrix (τ* = 0.0383)",
        "Table 9.": "Operational Alert Tier Performance",
        "Table 10.": "Subgroup Performance Audit",
        "Table 11.": "Global TreeSHAP Attributions",
        "Table 12.": "Operational Drift Monitoring Results",
        "Table 13.": "Team Workload Allocation",
        "Table 14.": "Team Member Sign-off",
        "Table 15.": "Quality Assurance Evidence and Boundaries",
        "Table 16.": "Pipeline B Execution Provenance",
    }

    table_caption_paragraphs = {}
    for p in doc.paragraphs:
        t = p.text.strip()
        for prefix, short_title in figure_captions.items():
            if t.startswith(prefix):
                if len(p.runs) >= 2:
                    p.runs[0].text = prefix + " "
                    p.runs[0].bold = True
                    p.runs[1].text = short_title
                    for r in p.runs[2:]:
                        r.text = ""
                else:
                    p.text = f"{prefix} {short_title}"
                break

        for prefix, short_title in table_captions.items():
            if t.startswith(prefix):
                if len(p.runs) >= 2:
                    p.runs[0].text = prefix + " "
                    p.runs[0].bold = True
                    p.runs[1].text = short_title
                    for r in p.runs[2:]:
                        r.text = ""
                else:
                    p.text = f"{prefix} {short_title}"
                table_caption_paragraphs[prefix] = p
                break

    # Relocate table captions to strictly below each table
    for t_idx in range(1, 17):
        prefix = f"Table {t_idx}."
        if prefix in table_caption_paragraphs:
            caption_p = table_caption_paragraphs[prefix]
            target_tbl = doc.tables[t_idx]
            target_tbl._element.addnext(caption_p._element)

    # ---------------------------------------------------------
    # 7. Save Intermediate DOCX & Inject High-Res / Cropped Images
    # ---------------------------------------------------------
    temp_docx = BASE_DIR / "temp_clean_report.docx"
    doc.save(temp_docx)

    image_replacements = {
        "word/media/image3.png": CROPPED_DIR / "fig_run10_clean.png",
        "word/media/image4.png": CROPPED_DIR / "fig_run12_clean.png",
        "word/media/image5.png": CROPPED_DIR / "fig_dispatch_clean.png",
        "word/media/image6.png": CROPPED_DIR / "fig_commits_clean.png",
        "word/media/image8.png": CROPPED_DIR / "fig_jira_backlog_clean.png",
        "word/media/image9.png": FIGURES_DIR / "fig_b_pr_curve.png",
        "word/media/image10.png": FIGURES_DIR / "fig_b_alert_tradeoff.png",
        "word/media/image11.png": FIGURES_DIR / "fig_b_shap_global.png",
    }

    print("\n[*] Injecting verified and clean figures into docx archive...")
    temp_final_docx = BASE_DIR / "temp_final_clean.docx"
    with zipfile.ZipFile(temp_docx, "r") as zin:
        with zipfile.ZipFile(temp_final_docx, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                if item.filename in image_replacements:
                    source_path = image_replacements[item.filename]
                    if source_path.exists():
                        print(f"  [+] Injected {source_path.name} -> {item.filename} ({source_path.stat().st_size:,} bytes)")
                        zout.writestr(item, source_path.read_bytes())
                    else:
                        zout.writestr(item, zin.read(item.filename))
                else:
                    zout.writestr(item, zin.read(item.filename))

    temp_docx.unlink(missing_ok=True)

    # Save to local repository
    shutil.copy2(temp_final_docx, OUTPUT_LOCAL)
    print(f"  [+] Saved Local Output: {OUTPUT_LOCAL.resolve()} ({OUTPUT_LOCAL.stat().st_size:,} bytes)")

    # Save to unlocked clean copy
    try:
        shutil.copy2(temp_final_docx, OUTPUT_CLEAN)
        print(f"  [+] Saved Clean Project Output: {OUTPUT_CLEAN.resolve()} ({OUTPUT_CLEAN.stat().st_size:,} bytes)")
    except Exception as e:
        print(f"  [!] Note: {e}")

    try:
        shutil.copy2(temp_final_docx, OUTPUT_DOWNLOADS)
        print(f"  [+] Synced to Downloads: {OUTPUT_DOWNLOADS.resolve()}")
    except PermissionError:
        print(f"  [!] Note: '{OUTPUT_DOWNLOADS.name}' is currently locked by Word. Please close Word to sync directly.")

    temp_final_docx.unlink(missing_ok=True)
    print("=" * 75)
    print("FINISHED RECOMPILING CLEAN ACADEMIC PROJECT REPORT!")
    print("=" * 75)

if __name__ == "__main__":
    recompile_clean_report()
