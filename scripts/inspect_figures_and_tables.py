import docx
import re
from pathlib import Path

doc = docx.Document('F:/Downloads/ai_ml/TASK3_FINAL_REPORT_PIPELINE_B.docx')
body = doc._body._element

print("="*60)
print("INSPECTING DOCUMENT ELEMENTS")
print("="*60)

for idx, child in enumerate(body):
    tag = child.tag.split('}')[-1]
    if tag == 'p':
        xml = child.xml
        embeds = re.findall(r'r:embed="([^"]+)"', xml)
        p = docx.text.paragraph.Paragraph(child, doc)
        t = p.text.strip()
        if embeds:
            # find target in part relationships
            targets = []
            for r_id in embeds:
                rel = doc.part.rels.get(r_id)
                targets.append(rel.target_ref if rel else r_id)
            print(f"Elem {idx:3d} (IMG): {targets} | text: {t[:40]}")
        if t.startswith("Figure ") or t.startswith("Table "):
            print(f"Elem {idx:3d} ({'FIG' if t.startswith('Figure') else 'TBL'} CAPTION): {t[:80]}")
    elif tag == 'tbl':
        t = docx.table.Table(child, doc)
        header = ' | '.join(cell.text.strip().replace('\n', ' ') for cell in t.rows[0].cells)[:70]
        print(f"Elem {idx:3d} [TABLE]: {header}")
