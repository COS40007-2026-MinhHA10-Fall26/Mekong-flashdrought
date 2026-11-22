import docx

doc = docx.Document('F:/Downloads/ai_ml/TASK3_FINAL_REPORT_PIPELINE_B.docx')

# Inspect document body elements in document order (paragraphs and tables)
body = doc._body._element
p_count = 0
t_count = 0
elements = []

for child in body:
    if child.tag.endswith('p'):
        p = docx.text.paragraph.Paragraph(child, doc)
        text = p.text.strip()
        if text.startswith('Table ') or text.startswith('Figure '):
            elements.append(('CAPTION', text[:80]))
    elif child.tag.endswith('tbl'):
        t_count += 1
        elements.append(('TABLE', f'Table #{t_count}'))

print(f"Total elements recorded: {len(elements)}")
for i, (kind, desc) in enumerate(elements):
    print(f"{i:2d}: [{kind:<7}] {desc}")
