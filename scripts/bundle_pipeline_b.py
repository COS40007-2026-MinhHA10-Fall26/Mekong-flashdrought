"""Package verified Pipeline B outputs into run_B_local_outputs.zip according to Section 9."""

import os
import shutil
import zipfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
ZIP_PATH = BASE_DIR / "run_B_local_outputs.zip"
BUNDLE_DIR = BASE_DIR / "run_B_local_outputs"


def bundle_pipeline_b() -> None:
    print("=" * 70, flush=True)
    print("PACKAGING PIPELINE B DELIVERABLES (run_B_local_outputs.zip)", flush=True)
    print("=" * 70, flush=True)

    if BUNDLE_DIR.exists():
        shutil.rmtree(BUNDLE_DIR)
    BUNDLE_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Copy reports/pipeline_b
    src_reports = BASE_DIR / "reports/pipeline_b"
    dst_reports = BUNDLE_DIR / "reports/pipeline_b"
    if src_reports.exists():
        shutil.copytree(src_reports, dst_reports)
        print(f"[+] Included: reports/pipeline_b/ ({len(list(dst_reports.rglob('*')))} files)", flush=True)

    # 2. Copy artifacts
    src_artifacts = BASE_DIR / "artifacts"
    dst_artifacts = BUNDLE_DIR / "artifacts"
    if src_artifacts.exists():
        shutil.copytree(src_artifacts, dst_artifacts)
        print(f"[+] Included: artifacts/ ({len(list(dst_artifacts.rglob('*')))} files)", flush=True)

    # 3. Copy monitoring
    src_monitoring = BASE_DIR / "monitoring"
    dst_monitoring = BUNDLE_DIR / "monitoring"
    if src_monitoring.exists():
        shutil.copytree(src_monitoring, dst_monitoring)
        print(f"[+] Included: monitoring/ ({len(list(dst_monitoring.rglob('*')))} files)", flush=True)

    # 4. Copy metrics.txt, model_results.png & TASK3_FINAL_REPORT_PIPELINE_B.docx
    for extra in ["metrics.txt", "model_results.png", "TASK3_FINAL_REPORT_PIPELINE_B.docx"]:
        src_extra = BASE_DIR / extra
        if src_extra.exists():
            shutil.copy2(src_extra, BUNDLE_DIR / extra)
            print(f"[+] Included root file: {extra}", flush=True)

    # 5. Compress into ZIP
    if ZIP_PATH.exists():
        ZIP_PATH.unlink()

    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED) as zipf:
        for root, _, files in os.walk(BUNDLE_DIR):
            for file in files:
                full_path = Path(root) / file
                rel_path = full_path.relative_to(BUNDLE_DIR)
                zipf.write(full_path, rel_path)

    zip_size = ZIP_PATH.stat().st_size
    print(f"\n[+] Successfully created {ZIP_PATH.resolve()} ({zip_size:,} bytes)", flush=True)
    print("=" * 70, flush=True)


if __name__ == "__main__":
    bundle_pipeline_b()
