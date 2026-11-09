# 📸 Task 3 Screenshot Evidence Checklist & Submission Guide

**Assessment:** Applied Project Task 3: Scaling & Monitoring AI Systems (50 Points)  
**Unit:** COS40007 Artificial Intelligence for Engineering — Swinburne University of Technology  
**Group:** Studio Session 5 | Group No. 5  
**Document Companion to:** [`TASK3_FINAL_REPORT_TEMPLATE.docx`](file:///F:/Downloads/ai_ml/docs/reports/TASK3_FINAL_REPORT_TEMPLATE.docx)

---

## ⚠️ Mandatory Assessor Requirement (Canvas Prompt)

> *"The best way is to include screenshots of the address bar showing your group number for each point in the rubric. Simply copy the Rubric heading and add screenshots."*

Every screenshot pasted into the Word template **MUST clearly show the Browser Address Bar** with the repository or Jira workspace URL to prove that the work was executed inside Group 5's sanctioned environments.

---

## 📋 Comprehensive Screenshot Matrix (11 Figures)

| Figure # | Target Report Chapter | Required Screen & UI Elements | Exact URL to Navigate To | Mandatory Address Bar Requirement | Role Owner |
| :---: | :--- | :--- | :--- | :--- | :---: |
| **Figure 1.1** | `1.2 Event-Driven Retraining Trigger` | GitHub Actions run summary page triggered by `push: paths data/**`. Show green success checkmark and commit hash. | `https://github.com/COS40007-2026-MinhHA10-Fall26/Mekong-flashdrought/actions` | Must show `.../actions/runs/[RUN_ID]` | David |
| **Figure 1.2** | `1.3 Scheduled Retraining Trigger` | GitHub Actions workflow execution log showing trigger event: `schedule` (cron). | `https://github.com/COS40007-2026-MinhHA10-Fall26/Mekong-flashdrought/actions` | Must show `.../actions/workflows/train.yml` | David |
| **Figure 1.3** | `1.4 Manual Workflow Dispatch` | GitHub Actions interactive `Run workflow` dropdown modal with branch selection and inputs, plus triggered run. | `https://github.com/COS40007-2026-MinhHA10-Fall26/Mekong-flashdrought/actions/workflows/train.yml` | Must show `.../actions/workflows/train.yml` | David |
| **Figure 2.1** | `2.3 Repository Commit History` | GitHub repository Commits tab displaying semantic commit messages (`feat:`, `fix:`, `docs:`) and authors. | `https://github.com/COS40007-2026-MinhHA10-Fall26/Mekong-flashdrought/commits/main` | Must show `.../commits/main` | Minh |
| **Figure 2.2** | `2.3 Merged Pull Requests` | Merged Pull Request #2 page displaying purple `Merged` badge, comprehensive description, and author/reviewer discussion. | `https://github.com/COS40007-2026-MinhHA10-Fall26/Mekong-flashdrought/pull/2` | Must show `.../pull/2` | Minh |
| **Figure 3.1** | `3.4 DVC Pipeline Reproduction` | Terminal output executing `dvc repro` showing pipeline stages (`preprocess` ➔ `monitor` ➔ `train` ➔ `evaluate`). | Local PowerShell / VS Code Terminal | Terminal prompt showing `F:\Downloads\ai_ml>` | David |
| **Figure 3.2** | `3.2 DagsHub Remote Data Storage` | DagsHub Web Dashboard showing versioned `flash_drought_dataset.parquet`, DVC remote storage status, and commit hash. | `https://dagshub.com/[USERNAME]/Mekong-flashdrought` | Must show `https://dagshub.com/...` | David |
| **Figure 4.1** | `4.3 CI/CD Workflow Runs Matrix` | GitHub Actions workflow history dashboard showing consecutive successful green runs across triggers. | `https://github.com/COS40007-2026-MinhHA10-Fall26/Mekong-flashdrought/actions` | Must show `.../actions` | David |
| **Figure 4.2** | `4.2 Step-by-Step CI Runner Logs` | GitHub Actions runner logs expanding the `Monitor Data Drift` and `Train Model` execution steps. | `https://github.com/COS40007-2026-MinhHA10-Fall26/Mekong-flashdrought/actions/runs/[RUN_ID]/job/...` | Must show `.../actions/runs/[RUN_ID]/job/...` | David |
| **Figure 4.3** | `4.3 Centralized Artifacts Panel` | GitHub Actions run summary page scrolled down to the `Artifacts` section showing downloadable zip files. | `https://github.com/COS40007-2026-MinhHA10-Fall26/Mekong-flashdrought/actions/runs/[RUN_ID]` | Must show `.../actions/runs/[RUN_ID]` | David |
| **Figure 5.1** | `5.3 Jira Active Sprint Scrum Board` | Jira Scrum Board showing active Sprint cards (`SCRUM-10`, `SCRUM-12`, `SCRUM-13`) moved to the `Done` column. | `https://mekong-flashdrought.atlassian.net/jira/software/projects/SCRUM/boards/1` | Must show `.../jira/software/projects/SCRUM/boards/1` | Hung |
| **Figure 5.2** | `5.3 Jira Product Backlog` | Jira Backlog view demonstrating cleared Task 3 user stories and organized upcoming sprint epics. | `https://mekong-flashdrought.atlassian.net/jira/software/projects/SCRUM/boards/1/backlog` | Must show `.../boards/1/backlog` | Hung |

---

## 🎨 Project Visual Figures (Already Generated in Repo)

In addition to the browser screenshots above, the following 2 diagnostic figures were generated during model optimization and can be inserted directly into **Chapter 6**:

1. **Figure 6.1 (Diagnostic Model Evaluation Quad-Panel):**  
   - File path: [`model_results.png`](file:///F:/Downloads/ai_ml/model_results.png)  
   - Description: ROC and PR curves, reliability calibration diagram, threshold optimization sweep ($\tau^* = 0.0424$), and cumulative gains curve.
2. **Figure 6.2 (Population Stability Index Drift Summary):**  
   - File path: [`reports/drift_summary.png`](file:///F:/Downloads/ai_ml/reports/drift_summary.png)  
   - Description: Horizontal bar chart showing feature-level PSIs with Warning ($0.10$) and Critical ($0.25$) threshold markers.

---

## 💡 Quick Tips for High Marks (50/50 Rubric)
1. **Never crop out the top of the browser!** Always capture the URL bar showing `github.com/...` or `atlassian.net/...`.
2. **Use Snipping Tool (Windows + Shift + S)** in 'Window Snip' mode or 'Rectangular Snip' ensuring the address bar is included.
3. Open [`TASK3_FINAL_REPORT_TEMPLATE.docx`](file:///F:/Downloads/ai_ml/docs/reports/TASK3_FINAL_REPORT_TEMPLATE.docx) in Microsoft Word, click on each `[ INSERT SCREENSHOT HERE ]` frame, and press `Ctrl + V` to paste your image directly into the frame.
4. Review the Guidance Boxes under each subsection, fill in your team's brief descriptions, and then delete the blue guidance boxes before exporting to PDF!
