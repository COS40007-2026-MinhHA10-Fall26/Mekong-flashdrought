"""
Chart & Diagram Generator Script for Task 3 Report
Generates publication-quality figures at 300 DPI:
1. reports/figures/retraining_architecture.png (CI/CD Retraining Multi-Trigger Flowchart)
2. reports/figures/dvc_pipeline_dag.png (DVC 3-Stage Pipeline DAG)
3. reports/figures/model_benchmark_bars.png (Baseline vs Optimized Model Skill Metrics)
"""

import os
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np

OUTPUT_DIR = r"F:\Downloads\ai_ml\reports\figures"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Common styling
plt.rcParams['font.sans-serif'] = 'DejaVu Sans'
plt.rcParams['axes.edgecolor'] = '#94A3B8'
plt.rcParams['axes.linewidth'] = 0.8

def generate_retraining_architecture():
    """Figure 1.0: Multi-Trigger Automated Retraining Architecture."""
    fig, ax = plt.subplots(figsize=(10, 4.8), dpi=300)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5)
    ax.axis('off')
    
    # Background card
    bg = patches.FancyBboxPatch((0.1, 0.1), 9.8, 4.8, boxstyle="round,pad=0.1,rounding_size=0.15",
                                facecolor="#F8FAFC", edgecolor="#CBD5E1", linewidth=1.2)
    ax.add_patch(bg)
    
    # Title
    ax.text(5.0, 4.65, "Automated Multi-Trigger Retraining Pipeline Architecture (GitHub Actions & DVC)",
            ha="center", va="center", fontsize=11, fontweight="bold", color="#1B365D")
    
    # 3 Trigger Boxes (Left)
    triggers = [
        ("Event-Driven Push\npaths: ['data/new_data/**']", 3.7, "#3B82F6"),
        ("Scheduled Cron\n0 1 * * * (Daily/Pre-dry)", 2.4, "#8B5CF6"),
        ("Manual Dispatch\nworkflow_dispatch", 1.1, "#059669")
    ]
    for label, y, col in triggers:
        b = patches.FancyBboxPatch((0.4, y - 0.45), 2.3, 0.9, boxstyle="round,pad=0.08,rounding_size=0.1",
                                   facecolor="#FFFFFF", edgecolor=col, linewidth=1.5)
        ax.add_patch(b)
        ax.text(1.55, y, label, ha="center", va="center", fontsize=8.2, fontweight="bold", color="#1E293B")
        # Direct clean arrow to runner
        ax.annotate("", xy=(3.2, 2.5), xytext=(2.7, y),
                    arrowprops=dict(arrowstyle="-|>", color=col, lw=1.5))

    # GitHub Actions Runner Box (Center)
    runner_box = patches.FancyBboxPatch((3.2, 0.5), 4.3, 3.8, boxstyle="round,pad=0.1,rounding_size=0.12",
                                        facecolor="#EFF6FF", edgecolor="#2563EB", linewidth=1.5)
    ax.add_patch(runner_box)
    ax.text(5.35, 4.05, "GitHub Actions Runner (Ubuntu-latest)", ha="center", va="center", fontsize=9.5, fontweight="bold", color="#1E40AF")
    
    # Steps inside runner
    steps = [
        ("1. dvc pull (DagsHub S3 Remote)", 3.45, "#DBEAFE", "#1E3A8A"),
        ("2. preprocess_new_data.py (Schema Validate & Merge)", 2.8, "#DBEAFE", "#1E3A8A"),
        ("3. monitor.py (Compute PSI & KS Feature Drift)", 2.15, "#FEF3C7", "#92400E"),
        ("4. Conditional Gatekeeper: PSI >= 0.25?", 1.5, "#FEE2E2", "#991B1B"),
        ("5. model.py (Retrain & Calibrate LightGBM)", 0.85, "#DCFCE7", "#166534")
    ]
    for text, y, fill, text_col in steps:
        sb = patches.FancyBboxPatch((3.4, y - 0.22), 3.9, 0.44, boxstyle="round,pad=0.05,rounding_size=0.08",
                                    facecolor=fill, edgecolor=text_col, linewidth=1.0)
        ax.add_patch(sb)
        ax.text(5.35, y, text, ha="center", va="center", fontsize=8.0, fontweight="bold", color=text_col)
        if y > 0.85:
            ax.annotate("", xy=(5.35, y - 0.23), xytext=(5.35, y - 0.12),
                        arrowprops=dict(arrowstyle="-|>", color="#94A3B8", lw=1.0))
            
    # Right Output Boxes (Artifacts)
    ax.annotate("", xy=(7.9, 2.65), xytext=(7.5, 2.15),
                arrowprops=dict(arrowstyle="-|>", color="#D97706", lw=1.5))
    ax.annotate("", xy=(7.9, 1.25), xytext=(7.5, 0.85),
                arrowprops=dict(arrowstyle="-|>", color="#16A34A", lw=1.5))
    
    out1 = patches.FancyBboxPatch((7.9, 2.2), 1.8, 0.9, boxstyle="round,pad=0.08,rounding_size=0.1",
                                  facecolor="#FFFFFF", edgecolor="#D97706", linewidth=1.5)
    ax.add_patch(out1)
    ax.text(8.8, 2.65, "Monitoring Reports\nreports/drift_report.json\nreports/drift_summary.png",
            ha="center", va="center", fontsize=7.2, color="#1E293B", linespacing=1.2)
    
    out2 = patches.FancyBboxPatch((7.9, 0.8), 1.8, 0.9, boxstyle="round,pad=0.08,rounding_size=0.1",
                                  facecolor="#FFFFFF", edgecolor="#16A34A", linewidth=1.5)
    ax.add_patch(out2)
    ax.text(8.8, 1.25, "Model Artifacts\nlightgbm_model.joblib\nevaluation_metrics.json",
            ha="center", va="center", fontsize=7.2, color="#1E293B", linespacing=1.2)

    plt.tight_layout()
    out_file = os.path.join(OUTPUT_DIR, "retraining_architecture.png")
    plt.savefig(out_file, dpi=300, bbox_inches='tight')
    plt.close()
    print("Generated:", out_file)

def generate_dvc_pipeline_dag():
    """Figure 3.0: DVC 3-Stage Pipeline Directed Acyclic Graph (DAG)."""
    fig, ax = plt.subplots(figsize=(9.5, 3.8), dpi=300)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 4)
    ax.axis('off')
    
    bg = patches.FancyBboxPatch((0.1, 0.1), 9.8, 3.8, boxstyle="round,pad=0.1,rounding_size=0.15",
                                facecolor="#F8FAFC", edgecolor="#CBD5E1", linewidth=1.2)
    ax.add_patch(bg)
    ax.text(5.0, 3.65, "DVC Reproducible Pipeline Directed Acyclic Graph (dvc.yaml)", ha="center", va="center", fontsize=11, fontweight="bold", color="#1B365D")
    
    stages = [
        ("STAGE 1: preprocess", "cmd: python preprocess_new_data.py\n\nInputs:\n• data/new_data/*.csv\n• flash_drought_dataset.parquet\n\nOutputs:\n• training_dataset.parquet\n• latest_batch.parquet\n• data_version.txt", 1.8, "#3B82F6"),
        ("STAGE 2: monitor", "cmd: python monitor.py\n\nInputs:\n• training_dataset.parquet\n• latest_batch.parquet\n\nOutputs:\n• reports/drift_report.json\n• reports/drift_summary.png\n• monitoring_metrics.json", 5.0, "#F59E0B"),
        ("STAGE 3: train", "cmd: python model.py\n\nInputs:\n• training_dataset.parquet\n\nOutputs:\n• lightgbm_model.joblib\n• feature_columns.json\n• evaluation_metrics.json\n• model_results.png", 8.2, "#10B981")
    ]
    
    for title, desc, x, col in stages:
        box = patches.FancyBboxPatch((x - 1.35, 0.4), 2.7, 2.8, boxstyle="round,pad=0.08,rounding_size=0.1",
                                     facecolor="#FFFFFF", edgecolor=col, linewidth=1.5)
        ax.add_patch(box)
        t_box = patches.FancyBboxPatch((x - 1.35, 2.8), 2.7, 0.4, boxstyle="round,pad=0.02,rounding_size=0.05",
                                       facecolor=col, edgecolor=col, linewidth=1.0)
        ax.add_patch(t_box)
        ax.text(x, 3.0, title, ha="center", va="center", fontsize=8.5, fontweight="bold", color="#FFFFFF")
        ax.text(x - 1.2, 1.6, desc, ha="left", va="center", fontsize=7.2, color="#1E293B", linespacing=1.2)
        
    ax.annotate("", xy=(3.55, 1.8), xytext=(3.25, 1.8),
                arrowprops=dict(arrowstyle="-|>", color="#475569", lw=2.0))
    ax.annotate("", xy=(6.75, 1.8), xytext=(6.45, 1.8),
                arrowprops=dict(arrowstyle="-|>", color="#475569", lw=2.0))

    plt.tight_layout()
    out_file = os.path.join(OUTPUT_DIR, "dvc_pipeline_dag.png")
    plt.savefig(out_file, dpi=300, bbox_inches='tight')
    plt.close()
    print("Generated:", out_file)

def generate_model_benchmark_bars():
    """Figure 6.0: Model Performance Comparison Bar Chart."""
    fig, ax = plt.subplots(figsize=(8.5, 4.0), dpi=300)
    
    metrics = ["POD (Hit Rate)", "CSI (Threat Score)", "Harmonic F1", "PR-AUC", "BSS (Skill vs Clim)"]
    baseline = [0.0932, 0.0468, 0.0894, 0.0694, -0.0100]
    optimized = [0.3051, 0.0716, 0.1336, 0.0664, +0.0044]
    
    y = np.arange(len(metrics))
    height = 0.35
    
    rects1 = ax.barh(y - height/2, baseline, height, label="Legacy Baseline (model.py)", color="#94A3B8", edgecolor="#64748B")
    rects2 = ax.barh(y + height/2, optimized, height, label="Optimized Production Model", color="#1B365D", edgecolor="#0F172A")
    
    ax.set_title("Test Set Meteorological Skill Comparison (2019–2025)", fontsize=11, fontweight="bold", color="#1B365D", pad=12)
    ax.set_yticks(y)
    ax.set_yticklabels(metrics, fontsize=9.0, fontweight="bold", color="#334155")
    ax.set_xlabel("Skill Score Value", fontsize=9.0, color="#334155")
    ax.axvline(0, color="#CBD5E1", linewidth=0.8, linestyle="--")
    ax.grid(axis='x', linestyle=':', alpha=0.6)
    ax.legend(frameon=True, facecolor="#F8FAFC", edgecolor="#CBD5E1", loc="lower right", fontsize=8.5)
    
    for rect in rects2:
        w = rect.get_width()
        x_pos = w + 0.008 if w >= 0 else 0.008
        ax.text(x_pos, rect.get_y() + rect.get_height()/2, f"{w:.4f}",
                va="center", ha="left", fontsize=8.0, fontweight="bold", color="#1B365D")
        
    for rect in rects1:
        w = rect.get_width()
        x_pos = w + 0.008 if w >= 0 else w - 0.035
        ax.text(x_pos, rect.get_y() + rect.get_height()/2, f"{w:.4f}",
                va="center", ha="left", fontsize=7.5, color="#64748B")

    ax.set_xlim(-0.04, 0.36)
    plt.tight_layout()
    out_file = os.path.join(OUTPUT_DIR, "model_benchmark_bars.png")
    plt.savefig(out_file, dpi=300, bbox_inches='tight')
    plt.close()
    print("Generated:", out_file)

if __name__ == "__main__":
    generate_retraining_architecture()
    generate_dvc_pipeline_dag()
    generate_model_benchmark_bars()
