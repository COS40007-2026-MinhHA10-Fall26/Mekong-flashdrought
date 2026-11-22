import docx

doc = docx.Document('F:/Downloads/ai_ml/TASK3_FINAL_REPORT_PIPELINE_B.docx')
for p in doc.paragraphs:
    t = p.text.strip()
    if t.startswith('Figure 1.') or t.startswith('Table 1.'):
        print(f"[{t[:10]}]: style={p.style.name}, align={p.alignment}")
        for r in p.runs[:4]:
            print(f"   run: text='{r.text}', bold={r.bold}, italic={r.italic}")
