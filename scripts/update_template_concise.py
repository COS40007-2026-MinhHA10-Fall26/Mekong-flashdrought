"""
Concise Academic Report Builder Script (.docx)
Unit: COS40007 Artificial Intelligence for Engineering — Swinburne University of Technology
Updates: F:\Downloads\TASK3_FINAL_REPORT_TEMPLATE.docx
Mirrors to: F:\Downloads\ai_ml\docs\reports\TASK3_FINAL_REPORT_TEMPLATE.docx
"""

import os
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

FIG_DIR = r"F:\Downloads\ai_ml\reports\figures"

def set_cell_shading(cell, color_hex):
    shading_elm = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{color_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading_elm)

def set_cell_margins(cell, top=120, bottom=120, left=150, right=150):
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        f'</w:tcMar>'
    )
    cell._tc.get_or_add_tcPr().append(tcMar)

def set_callout_box_borders(cell, border_color="C8102E", fill_color="FFFBEB"):
    set_cell_shading(cell, fill_color)
    set_cell_margins(cell, top=120, bottom=120, left=180, right=160)
    tcBorders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:top w:val="none"/>'
        f'<w:left w:val="single" w:sz="36" w:space="0" w:color="{border_color}"/>'
        f'<w:bottom w:val="none"/>'
        f'<w:right w:val="none"/>'
        f'</w:tcBorders>'
    )
    cell._tc.get_or_add_tcPr().append(tcBorders)

def set_figure_frame_borders(cell, border_color="94A3B8", fill_color="F8FAFC"):
    set_cell_shading(cell, fill_color)
    set_cell_margins(cell, top=160, bottom=160, left=180, right=180)
    tcBorders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:top w:val="dashed" w:sz="12" w:space="0" w:color="{border_color}"/>'
        f'<w:left w:val="dashed" w:sz="12" w:space="0" w:color="{border_color}"/>'
        f'<w:bottom w:val="dashed" w:sz="12" w:space="0" w:color="{border_color}"/>'
        f'<w:right w:val="dashed" w:sz="12" w:space="0" w:color="{border_color}"/>'
        f'</w:tcBorders>'
    )
    cell._tc.get_or_add_tcPr().append(tcBorders)

def add_management_guidance(doc, text):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    tbl.columns[0].width = Inches(6.5)
    cell = tbl.cell(0, 0)
    set_callout_box_borders(cell, border_color="C8102E", fill_color="FFFBEB")
    
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.15
    r_icon = p.add_run("MANAGEMENT TEMPLATE GUIDANCE (For Project Manager): ")
    r_icon.bold = True
    r_icon.font.name = "Calibri"
    r_icon.font.size = Pt(9.5)
    r_icon.font.color.rgb = RGBColor(0x92, 0x40, 0x0E)
    
    r_b = p.add_run(text)
    r_b.italic = True
    r_b.font.name = "Calibri"
    r_b.font.size = Pt(9.5)
    r_b.font.color.rgb = RGBColor(0x78, 0x35, 0x0F)
    
    p_sp = doc.add_paragraph()
    p_sp.paragraph_format.space_before = Pt(0)
    p_sp.paragraph_format.space_after = Pt(4)

def add_figure_placeholder(doc, fig_number, fig_title, address_bar_guideline, specific_prompt):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    tbl.columns[0].width = Inches(6.5)
    cell = tbl.cell(0, 0)
    set_figure_frame_borders(cell, border_color="94A3B8", fill_color="F8FAFC")
    
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    run_lbl = p.add_run("[ INSERT SCREENSHOT / FIGURE HERE ]\n")
    run_lbl.bold = True
    run_lbl.font.name = "Calibri"
    run_lbl.font.size = Pt(10)
    run_lbl.font.color.rgb = RGBColor(0x47, 0x55, 0x69)
    
    p2 = cell.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p2.paragraph_format.space_before = Pt(2)
    p2.paragraph_format.space_after = Pt(2)
    run_prompt = p2.add_run(specific_prompt + "\n")
    run_prompt.font.name = "Calibri"
    run_prompt.font.size = Pt(8.5)
    run_prompt.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)
    
    p3 = cell.add_paragraph()
    p3.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p3.paragraph_format.space_before = Pt(2)
    p3.paragraph_format.space_after = Pt(4)
    run_addr_lbl = p3.add_run("MANDATORY ADDRESS BAR REQUIREMENT: ")
    run_addr_lbl.bold = True
    run_addr_lbl.font.name = "Calibri"
    run_addr_lbl.font.size = Pt(8.5)
    run_addr_lbl.font.color.rgb = RGBColor(0xC8, 0x10, 0x2E)
    
    run_addr = p3.add_run(address_bar_guideline)
    run_addr.italic = True
    run_addr.font.name = "Calibri"
    run_addr.font.size = Pt(8.5)
    run_addr.font.color.rgb = RGBColor(0x99, 0x1B, 0x1B)
    
    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(4)
    p_cap.paragraph_format.space_after = Pt(10)
    run_cap_lbl = p_cap.add_run(f"Figure {fig_number}: ")
    run_cap_lbl.bold = True
    run_cap_lbl.font.name = "Calibri"
    run_cap_lbl.font.size = Pt(9.5)
    run_cap_lbl.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)
    
    run_cap_text = p_cap.add_run(fig_title)
    run_cap_text.italic = True
    run_cap_text.font.name = "Calibri"
    run_cap_text.font.size = Pt(9.5)
    run_cap_text.font.color.rgb = RGBColor(0x33, 0x41, 0x55)

def add_justified_body(doc, text):
    """Add body text with full justification (căn đều 2 bên)."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.15
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(11)
    r.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)
    return p

def add_math_formula(doc, formula_str, var_dict=None):
    """Add a clean, centered mathematical formula with compact term definitions below."""
    p_math = doc.add_paragraph()
    p_math.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_math.paragraph_format.space_before = Pt(6)
    p_math.paragraph_format.space_after = Pt(4)
    r_m = p_math.add_run(formula_str)
    r_m.bold = True
    r_m.font.name = "Cambria Math"
    r_m.font.size = Pt(12)
    r_m.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)
    
    if var_dict:
        tbl = doc.add_table(rows=len(var_dict), cols=2)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.autofit = False
        tbl.columns[0].width = Inches(1.5)
        tbl.columns[1].width = Inches(4.8)
        for i, (sym, desc) in enumerate(var_dict.items()):
            c1 = tbl.cell(i, 0)
            c2 = tbl.cell(i, 1)
            set_cell_shading(c1, "F8FAFC")
            set_cell_shading(c2, "FFFFFF")
            set_cell_margins(c1, top=60, bottom=60, left=100, right=100)
            set_cell_margins(c2, top=60, bottom=60, left=100, right=100)
            
            p1 = c1.paragraphs[0]
            p1.paragraph_format.space_before = Pt(1)
            p1.paragraph_format.space_after = Pt(1)
            r1 = p1.add_run(sym)
            r1.bold = True
            r1.font.name = "Cambria Math"
            r1.font.size = Pt(9.0)
            r1.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)
            
            p2 = c2.paragraphs[0]
            p2.paragraph_format.space_before = Pt(1)
            p2.paragraph_format.space_after = Pt(1)
            r2 = p2.add_run(desc)
            r2.font.name = "Calibri"
            r2.font.size = Pt(9.0)
            r2.font.color.rgb = RGBColor(0x33, 0x41, 0x55)
            
        p_sp = doc.add_paragraph()
        p_sp.paragraph_format.space_before = Pt(0)
        p_sp.paragraph_format.space_after = Pt(6)

def add_embedded_image(doc, img_path, fig_number, fig_title, width=Inches(6.2)):
    """Embed a generated high-resolution PNG chart with professional centered caption."""
    if os.path.exists(img_path):
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.space_before = Pt(6)
        p_img.paragraph_format.space_after = Pt(3)
        run_pic = p_img.add_run()
        run_pic.add_picture(img_path, width=width)
        
        p_cap = doc.add_paragraph()
        p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap.paragraph_format.space_before = Pt(2)
        p_cap.paragraph_format.space_after = Pt(10)
        r_lbl = p_cap.add_run(f"Figure {fig_number}: ")
        r_lbl.bold = True
        r_lbl.font.name = "Calibri"
        r_lbl.font.size = Pt(9.5)
        r_lbl.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)
        
        r_t = p_cap.add_run(fig_title)
        r_t.italic = True
        r_t.font.name = "Calibri"
        r_t.font.size = Pt(9.5)
        r_t.font.color.rgb = RGBColor(0x33, 0x41, 0x55)

def style_table(tbl, col_widths=None):
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    
    header_tr = tbl.rows[0]._tr.get_or_add_trPr()
    header_tr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
    
    for row_idx, row in enumerate(tbl.rows):
        is_header = (row_idx == 0)
        for col_idx, cell in enumerate(row.cells):
            if col_widths and col_idx < len(col_widths):
                cell.width = Inches(col_widths[col_idx])
            
            if is_header:
                set_cell_shading(cell, "1B365D")
                set_cell_margins(cell, top=120, bottom=120, left=120, right=120)
                for p in cell.paragraphs:
                    p.paragraph_format.space_before = Pt(2)
                    p.paragraph_format.space_after = Pt(2)
                    for r in p.runs:
                        r.bold = True
                        r.font.name = "Calibri"
                        r.font.size = Pt(9.5)
                        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            else:
                fill_color = "F8FAFC" if row_idx % 2 == 1 else "FFFFFF"
                set_cell_shading(cell, fill_color)
                set_cell_margins(cell, top=80, bottom=80, left=120, right=120)
                for p in cell.paragraphs:
                    p.paragraph_format.space_before = Pt(2)
                    p.paragraph_format.space_after = Pt(2)
                    for r in p.runs:
                        r.font.name = "Calibri"
                        r.font.size = Pt(9.0)
                        r.font.color.rgb = RGBColor(0x33, 0x41, 0x55)

def update_document():
    doc = Document()
    
    # Page setup
    for s in doc.sections:
        s.top_margin = Inches(1.0)
        s.bottom_margin = Inches(1.0)
        s.left_margin = Inches(1.0)
        s.right_margin = Inches(1.0)
        s.page_width = Inches(8.5)
        s.page_height = Inches(11.0)
        
        hp = s.header.paragraphs[0]
        hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hrun = hp.add_run("COS40007 Artificial Intelligence for Engineering | Group 5")
        hrun.font.name = "Calibri"
        hrun.font.size = Pt(8.5)
        hrun.font.color.rgb = RGBColor(0x94, 0xA3, 0xB8)
        
        fp = s.footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        frun = fp.add_run("Applied Project Task 3: Scaling & Monitoring AI Systems — Technical Report")
        frun.font.name = "Calibri"
        frun.font.size = Pt(8.5)
        frun.font.color.rgb = RGBColor(0x94, 0xA3, 0xB8)

    # Base Normal Style
    normal = doc.styles['Normal']
    normal.font.name = 'Calibri'
    normal.font.size = Pt(11)
    normal.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)
    normal.paragraph_format.line_spacing = 1.15
    normal.paragraph_format.space_after = Pt(6)

    # ==========================================
    # COVER PAGE
    # ==========================================
    p_inst = doc.add_paragraph()
    r_inst = p_inst.add_run("SWINBURNE UNIVERSITY OF TECHNOLOGY\nSchool of Science, Computing and Engineering Technologies")
    r_inst.bold = True
    r_inst.font.size = Pt(10)
    r_inst.font.color.rgb = RGBColor(0xC8, 0x10, 0x2E)

    p_sp = doc.add_paragraph()
    p_sp.paragraph_format.space_before = Pt(18)

    p_title = doc.add_paragraph()
    r_u = p_title.add_run("COS40007 ARTIFICIAL INTELLIGENCE FOR ENGINEERING\n")
    r_u.bold = True
    r_u.font.size = Pt(13)
    r_u.font.color.rgb = RGBColor(0x47, 0x55, 0x69)
    
    r_t = p_title.add_run("Applied Project Task 3: Scaling & Monitoring AI Systems\n")
    r_t.bold = True
    r_t.font.size = Pt(21)
    r_t.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)
    
    r_sub = p_title.add_run("Machine Learning-Based Flash Drought Onset Prediction in the Mekong Delta Using Open Gridded Climate Data")
    r_sub.italic = True
    r_sub.font.size = Pt(12)
    r_sub.font.color.rgb = RGBColor(0x33, 0x41, 0x55)

    p_r = doc.add_paragraph()
    p_r.paragraph_format.space_before = Pt(4)
    p_r.paragraph_format.space_after = Pt(14)
    r_rule = p_r.add_run("—" * 55)
    r_rule.font.color.rgb = RGBColor(0xCB, 0xD5, 0xE1)

    # Metadata
    p_meta = doc.add_paragraph()
    def add_meta(lbl, v):
        r1 = p_meta.add_run(f"{lbl}: ")
        r1.bold = True
        r1.font.size = Pt(9.5)
        r1.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)
        r2 = p_meta.add_run(f"{v}\n")
        r2.font.size = Pt(9.5)
        r2.font.color.rgb = RGBColor(0x33, 0x41, 0x55)

    add_meta("Project Team", "TEAM MEKONG (Group 5 · Studio Session 5 · Studio 9 Integration)")
    add_meta("Assessment Title", "Applied Project Task 3 — Scaling & Monitoring AI Systems (50 Points)")
    add_meta("Submission Deadline", "26 November 2026 (Due 23:59)")
    add_meta("GitHub Repository", "https://github.com/COS40007-2026-MinhHA10-Fall26/Mekong-flashdrought")
    add_meta("Jira Scrum Board", "https://mekong-flashdrought.atlassian.net/jira/software/projects/SCRUM/boards/1")
    add_meta("Confluence Space", "https://mekong-flashdrought.atlassian.net/wiki/spaces/MFD/overview")

    # Team Members Table
    p_tl = doc.add_paragraph()
    p_tl.paragraph_format.space_before = Pt(4)
    p_tl.paragraph_format.space_after = Pt(2)
    rtl = p_tl.add_run("Team Members and Engineering Role Allocation:")
    rtl.bold = True
    rtl.font.size = Pt(10)
    rtl.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)

    tbl_team = doc.add_table(rows=4, cols=4)
    for i, h in enumerate(["Student Name", "Student ID", "Engineering Role", "User Story Key"]):
        tbl_team.cell(0, i).paragraphs[0].text = h
    
    t_data = [
        ["Thanh Hung Pham", "104773186", "Management – Project Manager / Scrum Master", "US3 · SCRUM-12"],
        ["Minh Doan Hoang Huynh", "104777308", "AI/ML Engineer", "US1 · SCRUM-10"],
        ["Tien Dung Le (David)", "104977412", "DevOps / MLOps Engineer", "US2 · SCRUM-13"]
    ]
    for r_idx, r_vals in enumerate(t_data, start=1):
        for c_idx, val in enumerate(r_vals):
            tbl_team.cell(r_idx, c_idx).paragraphs[0].text = val
    style_table(tbl_team, [2.0, 1.2, 2.1, 1.2])

    doc.add_page_break()

    # ==========================================
    # PRELIMINARY: ACKNOWLEDGEMENT & EXEC SUMMARY
    # ==========================================
    p_ack = doc.add_paragraph()
    p_ack.paragraph_format.space_before = Pt(10)
    p_ack.paragraph_format.space_after = Pt(4)
    rack = p_ack.add_run("Acknowledgement of Country")
    rack.bold = True
    rack.font.size = Pt(14)
    rack.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)

    add_justified_body(
        doc,
        "We respectfully acknowledge the Wurundjeri Woi-wurrung people of the Kulin Nation, "
        "the Traditional Custodians of the lands on which Swinburne University of Technology campuses stand at Hawthorn, "
        "and pay our respects to their Elders past, present, and emerging. We recognise and celebrate their enduring connection "
        "to the land, waters, skies, and community, and we extend this deep respect to all Aboriginal and Torres Strait Islander peoples."
    )

    tbl_w = doc.add_table(rows=1, cols=1)
    tbl_w.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_w.columns[0].width = Inches(6.5)
    cw = tbl_w.cell(0, 0)
    set_callout_box_borders(cw, border_color="C8102E", fill_color="FEF2F2")
    pw = cw.paragraphs[0]
    rwt = pw.add_run("NOTICE CONCERNING ASSESSMENT MATERIAL\n")
    rwt.bold = True
    rwt.font.size = Pt(9.0)
    rwt.font.color.rgb = RGBColor(0x99, 0x1B, 0x1B)
    rwb = pw.add_run(
        "This project report has been compiled for assessment in COS40007 Artificial Intelligence for Engineering "
        "in accordance with Swinburne academic integrity standards. All software workflows, versioning artifacts, "
        "and reproducible pipelines reside in the verified group repository."
    )
    rwb.font.size = Pt(8.5)
    rwb.font.color.rgb = RGBColor(0x7F, 0x1D, 0x1D)

    # Executive Summary (Concise ~120 words)
    p_es = doc.add_paragraph()
    p_es.paragraph_format.space_before = Pt(12)
    p_es.paragraph_format.space_after = Pt(4)
    res = p_es.add_run("Executive Summary")
    res.bold = True
    res.font.size = Pt(14)
    res.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)

    add_justified_body(
        doc,
        "This report delivers the scaling and monitoring MLOps architecture for the Mekong Flash Drought Forecasting System, "
        "fulfilling the requirements of Swinburne Applied Project Task 3 and Studio Activity 9. "
        "Flash droughts in the Mekong Delta develop rapidly under intense evaporative demand and soil moisture decline, "
        "posing severe threats to regional rice agriculture. The legacy baseline model exhibited a 90.7% false negative rate "
        "due to arbitrary decision thresholds and tree overfitting. "
        "Our engineering team resolved this through: (1) LightGBM tree regularization and validation-tuned thresholding "
        "(tau* = 0.0424), delivering a 3.3x surge in detected onsets (POD = 0.3051) and capturing 55.1% under early advisory alerts; "
        "(2) Continuous data drift monitoring (monitor.py) via decile Population Stability Index (PSI) and Kolmogorov-Smirnov tests; "
        "(3) DVC data versioning with DagsHub cloud remote storage; and (4) An automated GitHub Actions CI/CD pipeline supporting "
        "push, scheduled, and manual triggers with automated artifact archival conforming to Studio 9 standards."
    )

    doc.add_page_break()

    # ==========================================
    # PRELIMINARY: TABLE OF CONTENTS
    # ==========================================
    p_toc = doc.add_paragraph()
    p_toc.paragraph_format.space_before = Pt(10)
    p_toc.paragraph_format.space_after = Pt(8)
    rtoc = p_toc.add_run("Table of Contents")
    rtoc.bold = True
    rtoc.font.size = Pt(14)
    rtoc.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)

    toc_rows = [
        ("Cover Page & Student Roster", "Page i"),
        ("Acknowledgement of Country & Assessment Notice", "Page ii"),
        ("Executive Summary", "Page iii"),
        ("Table of Contents", "Page iv"),
        ("1. Automated Pipeline Retraining Architecture", "Page 1"),
        ("    1.1 Operational Retraining Rationale in Flash Drought Forecasting", "Page 1"),
        ("    1.2 Event-Driven Retraining Pipeline on Observational Data Ingestion", "Page 2"),
        ("    1.3 Chronological Retraining Cycle via Scheduled Execution", "Page 2"),
        ("    1.4 Operator-Driven Pipeline Invocation via Manual Dispatch", "Page 3"),
        ("2. Version Control Strategy and Semantic Commit Conventions", "Page 4"),
        ("    2.1 Semantic Commit Conventions and Message Standardization", "Page 4"),
        ("    2.2 Feature Branching Topology and Peer Review Protocol", "Page 4"),
        ("    2.3 Audit of Repository Commit History and Merged Pull Requests", "Page 5"),
        ("3. Data Version Control and Remote Storage Management", "Page 6"),
        ("    3.1 Large-Scale Meteorological Dataset Versioning Principles", "Page 6"),
        ("    3.2 S3-Compatible Remote Storage Architecture on DagsHub", "Page 6"),
        ("    3.3 Reproducible Pipeline Orchestration via DVC Pipeline DAG", "Page 7"),
        ("    3.4 Pipeline Execution, Data Synchronization, and Reproducibility Verification", "Page 7"),
        ("4. Continuous Integration and Continuous Delivery Workflow", "Page 8"),
        ("    4.1 GitHub Actions Workflow Architecture and Runner Configuration", "Page 8"),
        ("    4.2 Execution Lifecycle: Environment Provisioning, Drift Gating, and Training", "Page 8"),
        ("    4.3 Automated Verification, Execution Logs, and Artifact Storage", "Page 9"),
        ("5. Agile Project Management and Collaborative Workflow (Management Template)", "Page 10"),
        ("    5.1 Jira Scrum Framework, Sprint Lifecycle, and Project Hierarchy", "Page 10"),
        ("    5.2 User Story Decomposition and Work Breakdown Structure", "Page 10"),
        ("    5.3 Sprint Execution, Cleared Backlog, and Burndown Velocity Analytics", "Page 11"),
        ("6. Model Performance Evaluation and System Drift Diagnostics", "Page 12"),
        ("    6.1 Centralized Artifact and Directory Architecture Standard", "Page 12"),
        ("    6.2 Model Regularization, Probability Calibration, and Skill Score Gains", "Page 12"),
        ("    6.3 Statistical Data Drift Monitoring Formulation and Validation", "Page 14"),
        ("7. Workload Distribution and Individual Contribution Statements (Template)", "Page 16"),
        ("    7.1 Workload Equity Breakdown Matrix", "Page 16"),
        ("    7.2 Individual Narrative Statements of Engineering Contributions", "Page 16"),
        ("    7.3 Team Collaboration Agreement and Consensus Sign-Off", "Page 17"),
        ("Appendix: Presentation Live Demo Protocol and Quality Assurance Audit (Template)", "Page 18")
    ]
    tbl_t = doc.add_table(rows=len(toc_rows), cols=2)
    tbl_t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for idx, (it, pg) in enumerate(toc_rows):
        c1 = tbl_t.cell(idx, 0)
        c2 = tbl_t.cell(idx, 1)
        p1 = c1.paragraphs[0]
        p1.paragraph_format.space_before = Pt(1)
        p1.paragraph_format.space_after = Pt(1)
        r1 = p1.add_run(it)
        r1.font.name = "Calibri"
        r1.font.size = Pt(8.5)
        if it.startswith(("1.", "2.", "3.", "4.", "5.", "6.", "7.", "App")):
            r1.bold = True
            r1.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)
        else:
            r1.font.color.rgb = RGBColor(0x47, 0x55, 0x69)
            
        p2 = c2.paragraphs[0]
        p2.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        p2.paragraph_format.space_before = Pt(1)
        p2.paragraph_format.space_after = Pt(1)
        r2 = p2.add_run(pg)
        r2.font.name = "Calibri"
        r2.font.size = Pt(8.5)
        r2.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)

    style_table(tbl_t, [5.3, 1.2])
    doc.add_page_break()

    # Section Headers
    def add_ch_head(num_str, title_str, rubric_str):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(2)
        r_n = p.add_run(f"{num_str}. {title_str}\n")
        r_n.bold = True
        r_n.font.name = "Calibri"
        r_n.font.size = Pt(14)
        r_n.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)
        
        ps = doc.add_paragraph()
        ps.paragraph_format.space_before = Pt(0)
        ps.paragraph_format.space_after = Pt(6)
        rm = ps.add_run(f"Assessment Rubric Mapping: {rubric_str}")
        rm.bold = True
        rm.font.size = Pt(8.5)
        rm.font.color.rgb = RGBColor(0xC8, 0x10, 0x2E)

    def add_sub_head(sub_str, title_str):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(f"{sub_str} {title_str}")
        r.bold = True
        r.font.name = "Calibri"
        r.font.size = Pt(11.5)
        r.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)

    # ==========================================
    # CHAPTER 1: RETRAINING ARCHITECTURE (CONCISE & JUSTIFIED)
    # ==========================================
    add_ch_head("1", "Automated Pipeline Retraining Architecture", "Automated Retraining Trigger (8 Points)")
    
    add_justified_body(
        doc,
        "Machine learning models operating in agro-meteorological forecasting degrade when underlying weather patterns shift. "
        "To achieve the 'Excellent' rubric standard, our team implemented a fully automated retraining pipeline inside GitHub Actions "
        "supporting three distinct operational trigger modalities: event-driven data pushes, scheduled cron execution, and on-demand manual dispatch."
    )
    
    # Embedded Architecture Chart
    arch_chart = os.path.join(FIG_DIR, "retraining_architecture.png")
    add_embedded_image(doc, arch_chart, "1.0", "System Retraining Architecture: Multi-Trigger Flowchart, Runner Steps, and Gating Logic")

    add_sub_head("1.1", "Operational Retraining Rationale in Flash Drought Forecasting")
    add_justified_body(
        doc,
        "Flash droughts in the Mekong Delta develop within 10 to 20 days due to rapid atmospheric evaporative demand and sharp soil moisture decline. "
        "The primary climate data source, ERA5-Land reanalysis from the Copernicus Climate Data Store, is published with a 5-day latency and aggregated into 5-day pentads. "
        "Because fixed historical training distributions (2000–2014) cannot account for recent climate shifts, automated retraining is essential prior to the dry season (November–April) "
        "to ensure newly verified climate records update model decision boundaries without manual developer intervention."
    )

    add_sub_head("1.2", "Event-Driven Retraining Pipeline on Observational Data Ingestion")
    add_justified_body(
        doc,
        "The automated pipeline is triggered on push events targeting incoming observation files: 'paths: [\"data/new_data/**\"]' in '.github/workflows/train.yml'. "
        "When an updated CSV (such as 'batch_2026_demo.csv') is pushed to the repository, the runner executes 'preprocess_new_data.py'. "
        "This script verifies column schemas, validates physical ranges (e.g. soil moisture rzsm in [0, 1], temperature in [-10C, 60C]), "
        "appends deduplicated rows to 'training_dataset.parquet', and updates MD5 checksums in 'artifacts/metadata/data_version.txt' before model retraining."
    )
    add_figure_placeholder(
        doc,
        "1.1",
        "Automated GitHub Actions Pipeline Execution Triggered by Data Push Event",
        "Must display 'https://github.com/COS40007-2026-MinhHA10-Fall26/Mekong-flashdrought/actions/runs/...' in the browser address bar.",
        "Take a screenshot of the GitHub Actions run details page showing the trigger event 'push: paths data/new_data/**' and successful execution checkmarks."
    )

    add_sub_head("1.3", "Chronological Retraining Cycle via Scheduled Execution")
    add_justified_body(
        doc,
        "A scheduled trigger is configured using POSIX cron syntax: 'schedule: - cron: \"0 1 * * *\"' (daily during testing, scheduled before the November dry season in production). "
        "The cron trigger autonomously executes DVC data pulling, runs drift detection against the baseline training distribution, "
        "and updates operational metrics without requiring manual intervention."
    )
    add_figure_placeholder(
        doc,
        "1.2",
        "Scheduled Workflow Run Execution Log and Cron Schedule Configuration",
        "Must display the repository GitHub Actions workflow history with the browser address bar showing the group repository URL.",
        "Take a screenshot showing the workflow run triggered by 'schedule (cron)' in the GitHub Actions dashboard."
    )

    add_sub_head("1.4", "Operator-Driven Pipeline Invocation via Manual Dispatch")
    add_justified_body(
        doc,
        "Emergency meteorological response is supported via the 'workflow_dispatch' trigger directive. "
        "Operators can manually invoke the retraining workflow from the GitHub UI with two configurable parameters: "
        "'force_retrain' (boolean flag to bypass the drift gatekeeper during unseasonal dry spells) and "
        "'psi_threshold' (string parameter to adjust drift sensitivity, defaulting to 0.25)."
    )
    add_figure_placeholder(
        doc,
        "1.3",
        "Manual Pipeline Dispatch via GitHub Actions workflow_dispatch Interface",
        "Must display the 'Run workflow' dropdown dialogue on the GitHub repository with the browser address bar clearly visible.",
        "Take a screenshot showing the interactive 'Run workflow' modal with branch selection and inputs, plus the resulting triggered run."
    )

    # ==========================================
    # CHAPTER 2: COMMIT STRUCTURE (CONCISE & JUSTIFIED)
    # ==========================================
    add_ch_head("2", "Version Control Strategy and Semantic Commit Conventions", "Commit Structure (4 Points)")
    
    add_justified_body(
        doc,
        "Our team adhered strictly to the Conventional Commits 1.0.0 standard across all development sprints, "
        "combining semantic commit prefixes, isolated feature branches, and peer-reviewed Pull Requests to guarantee traceability."
    )

    add_sub_head("2.1", "Semantic Commit Conventions and Message Standardization")
    add_justified_body(
        doc,
        "Commit messages follow the standardized structure: '<type>(<scope>): <imperative summary>'. "
        "Standard types utilized include 'feat:' (new modeling, monitoring, or CI capabilities), 'fix:' (runner or code repairs), "
        "'docs:' (technical documentation and templates), and 'chore:' (configuration and dependencies). "
        "Explicit scopes (e.g. 'model', 'mlops', 'ci', 'dvc', 'data') identify the affected component, enabling clear changelog audits."
    )

    add_sub_head("2.2", "Feature Branching Topology and Peer Review Protocol")
    add_justified_body(
        doc,
        "Direct commits to 'main' are prohibited. Development occurred on dedicated feature branches: "
        "'feat/model-optimization' (LightGBM tuning, isotonic calibration, monitor.py by Minh) and "
        "'feat/dvc-dagshub-pipeline' (DVC configuration, DagsHub remote, GitHub Actions by David). "
        "Branches were merged into 'main' exclusively through Pull Requests (PR #1, PR #2, PR #3) following automated CI verification and peer reviews."
    )

    add_sub_head("2.3", "Audit of Repository Commit History and Merged Pull Requests")
    add_justified_body(
        doc,
        "Table 2.1 presents the production commits merged into the 'main' branch, confirming semantic compliance and balanced team contribution."
    )

    # Real Commits Table
    tbl_c = doc.add_table(rows=11, cols=5)
    for i, h in enumerate(["Commit Hash", "Author", "Semantic Commit Message", "Scope", "Date"]):
        tbl_c.cell(0, i).paragraphs[0].text = h
    
    real_commits = [
        ["5f826a3", "David Le", "Merge pull request #3 from feat/dvc-dagshub-pipeline into main", "Merge Lineage", "14 Nov 2026"],
        ["a2a401c", "David Le", "fix(ci): ensure dvc pull restores the base dataset on the runner", "CI/CD Pipeline", "14 Nov 2026"],
        ["5974c60", "David Le", "fix(dvc): make dataset pointer visible to DVC", "DVC Config", "14 Nov 2026"],
        ["00f7a33", "David Le", "feat(ci): add data-push, scheduled and manual retraining workflow with drift gate", "GitHub Actions", "14 Nov 2026"],
        ["e81aeeb", "David Le", "feat(dvc): add preprocess stage to DVC pipeline", "DVC Pipeline", "14 Nov 2026"],
        ["e93ef1a", "David Le", "feat(monitor): accept separate operational batch and expose retrain flag to CI", "MLOps / Drift", "14 Nov 2026"],
        ["869b9f7", "Minh Doan Hoang Huynh", "Merge pull request #2 from feat/model-optimization into main", "Merge Lineage", "09 Nov 2026"],
        ["ab6741d", "Minh Doan Hoang Huynh", "docs(pr): translate Pull Request template and handoff guide to 100% academic English", "Documentation", "09 Nov 2026"],
        ["01dcac7", "Minh Doan Hoang Huynh", "feat(mlops): implement automated data drift monitoring and export Studio 9 artifacts", "MLOps / Drift", "09 Nov 2026"],
        ["c33649f", "Minh Doan Hoang Huynh", "feat(model): regularize LightGBM, integrate validation threshold tuning & isotonic calibration", "ML Algorithm", "09 Nov 2026"]
    ]
    for r_idx, r_vals in enumerate(real_commits, start=1):
        for c_idx, val in enumerate(r_vals):
            tbl_c.cell(r_idx, c_idx).paragraphs[0].text = val
    style_table(tbl_c, [1.0, 1.4, 2.5, 1.0, 0.6])

    p_c_cap = doc.add_paragraph()
    p_c_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_c_cap.paragraph_format.space_before = Pt(2)
    p_c_cap.paragraph_format.space_after = Pt(8)
    rcap = p_c_cap.add_run("Table 2.1: Audit of Production Commits Merged into Main Branch")
    rcap.italic = True
    rcap.font.size = Pt(8.5)
    rcap.font.color.rgb = RGBColor(0x33, 0x41, 0x55)

    add_figure_placeholder(
        doc,
        "2.1",
        "Repository Commit History Demonstrating Semantic Commit Standards",
        "Must display 'https://github.com/COS40007-2026-MinhHA10-Fall26/Mekong-flashdrought/commits/main' in the browser address bar.",
        "Take a screenshot of the GitHub repository's Commits page showing clean semantic commit messages, hashes, and author avatars."
    )
    add_figure_placeholder(
        doc,
        "2.2",
        "Merged Pull Request (PR #2) with Academic Description and Peer Review Trail",
        "Must display 'https://github.com/COS40007-2026-MinhHA10-Fall26/Mekong-flashdrought/pull/2' in the browser address bar.",
        "Take a screenshot of the closed/merged Pull Request #2 showing the merge badge, comprehensive description, and author/reviewer discussion."
    )

    # ==========================================
    # CHAPTER 3: DVC USAGE (CONCISE & JUSTIFIED)
    # ==========================================
    add_ch_head("3", "Data Version Control and Remote Storage Management", "DVC Usage (8 Points)")
    
    add_justified_body(
        doc,
        "To satisfy the 8-point rubric requirement for DVC usage with remote cloud storage, "
        "our team decoupled large dataset binaries from Git, establishing an S3-compatible remote on DagsHub "
        "and coordinating data transformations via a multi-stage reproducible pipeline."
    )

    add_sub_head("3.1", "Large-Scale Meteorological Dataset Versioning Principles")
    add_justified_body(
        doc,
        "The processed climate dataset ('flash_drought_dataset.parquet') contains 66,198 rows across 34 Mekong stations (16.38 MB). "
        "Tracking this binary file in Git would cause permanent repository bloat. "
        "Instead, DVC generates a lightweight pointer metadata file: 'data/processed/flash_drought_dataset.parquet.dvc', "
        "which records the cryptographic MD5 hash ('6a7de71c70ec46a7c9f966d6a5e66078') and byte size. "
        "Git tracks only the pointer file, while physical binaries reside in DVC remote storage."
    )

    add_sub_head("3.2", "S3-Compatible Remote Storage Architecture on DagsHub")
    add_justified_body(
        doc,
        "Remote cloud storage is hosted on DagsHub and configured in '.dvc/config': "
        "'url = https://dagshub.com/yuka3445dave/Mekong-flashdrought.dvc'. "
        "Authentication uses HTTP Basic Auth without exposing plaintext secrets in code: "
        "local developers use the git-ignored '.dvc/config.local' file, while GitHub Actions runners receive credentials "
        "dynamically from repository secrets ('DAGSHUB_USER' and 'DAGSHUB_TOKEN'). "
        "Executing 'dvc pull' restores all tracked data files in seconds."
    )

    add_sub_head("3.3", "Reproducible Pipeline Orchestration via DVC Pipeline DAG")
    add_justified_body(
        doc,
        "The pipeline is defined in 'dvc.yaml' as a 3-stage Directed Acyclic Graph (DAG) conforming to Studio 9: "
        "\n• 'preprocess': Runs 'preprocess_new_data.py', producing 'training_dataset.parquet', 'latest_batch.parquet', and 'data_version.txt'; "
        "\n• 'monitor': Runs 'monitor.py', generating 'reports/drift_report.json', 'monitoring_metrics.json', and 'reports/drift_summary.png'; "
        "\n• 'train': Runs 'model.py', outputting 'lightgbm_model.joblib', 'feature_columns.json', 'model_version.txt', and 'model_results.png'."
    )
    
    # Embedded DVC DAG Chart
    dvc_chart = os.path.join(FIG_DIR, "dvc_pipeline_dag.png")
    add_embedded_image(doc, dvc_chart, "3.0", "DVC Multi-Stage Reproducible Pipeline DAG (dvc.yaml)")

    add_sub_head("3.4", "Pipeline Execution, Data Synchronization, and Reproducibility Verification")
    add_justified_body(
        doc,
        "Running 'dvc repro' evaluates the DAG: unchanged stages are skipped and cached outputs restored immediately. "
        "Running 'dvc push' uploads newly generated model weights and drift plots to DagsHub, ensuring 100% deterministic reproducibility."
    )
    add_figure_placeholder(
        doc,
        "3.1",
        "DVC Pipeline Execution and Stage Tracking Terminal Output (dvc repro)",
        "Local terminal or CI runner log verifying command execution.",
        "Take a screenshot of the terminal showing 'dvc repro' running pipeline stages (preprocess -> monitor -> train)."
    )
    add_figure_placeholder(
        doc,
        "3.2",
        "DagsHub Remote Data Storage Dashboard and DVC Data Registry",
        "Must display 'https://dagshub.com/.../Mekong-flashdrought' in the browser address bar.",
        "Take a screenshot of the DagsHub web dashboard showing the versioned dataset (flash_drought_dataset.parquet), commit hash, and remote storage status."
    )

    # ==========================================
    # CHAPTER 4: GITHUB ACTIONS (CONCISE & JUSTIFIED)
    # ==========================================
    add_ch_head("4", "Continuous Integration and Continuous Delivery Workflow", "Final GitHub Actions Setup (12 Points)")
    
    add_justified_body(
        doc,
        "To achieve the full 12 points for GitHub Actions setup, our team engineered an automated workflow in '.github/workflows/train.yml'. "
        "The workflow automates environment setup, remote data pulling, data drift checking, conditional retraining, unit testing, and artifact uploading."
    )

    add_sub_head("4.1", "GitHub Actions Workflow Architecture and Runner Configuration")
    add_justified_body(
        doc,
        "The workflow executes on GitHub-hosted 'ubuntu-latest' runners under Python 3.12. "
        "Resilient execution is ensured via: (1) Concurrency group management ('retrain-${{ github.ref }}') preventing race conditions on shared DVC remotes; "
        "(2) Pip dependency caching via 'actions/cache@v4' keyed against 'requirements.txt' (reducing build times to under 15 seconds); "
        "and (3) Explicit UTF-8 environment enforcement ('PYTHONUTF8: 1')."
    )

    add_sub_head("4.2", "Execution Lifecycle: Environment Provisioning, Drift Gating, and Training")
    add_justified_body(
        doc,
        "The CI runner executes the following sequential steps on each invocation: "
        "\n1. Checks out repository code via 'actions/checkout@v4'; "
        "\n2. Sets up Python 3.12 and restores cached dependencies; "
        "\n3. Injects DagsHub credentials from secrets and pulls datasets via 'dvc pull'; "
        "\n4. Ingests and validates incoming batches ('dvc repro --force -s preprocess'); "
        "\n5. Runs statistical drift detection ('dvc repro --force -s monitor') to evaluate feature PSIs; "
        "\n6. Evaluates the retraining condition: "
        "'if: steps.monitor.outputs.retrain_required == \"true\" || github.event_name == \"schedule\" || github.event.inputs.force_retrain == \"true\"'; "
        "\n7. Retrains LightGBM and updates isotonic calibration only when drift is significant or retrain is forced ('dvc repro --force -s train'); "
        "\n8. Runs automated regression tests ('python -m pytest -q --ignore=tests/test_data_quality.py'); and "
        "\n9. Persists execution summaries in 'artifacts/metadata/last_run.txt'."
    )

    add_sub_head("4.3", "Automated Verification, Execution Logs, and Artifact Storage")
    add_justified_body(
        doc,
        "The workflow archives two separate packages via 'actions/upload-artifact@v4' with 'if: always()': "
        "'studio-artifacts' (serialized model booster, feature columns, evaluation metrics JSON, and diagnostic plots) and "
        "'monitoring-reports' (drift report JSON, drift summary bar plot, and append-only execution logs). "
        "This conforms completely to the centralized storage standard of Studio Activity 9."
    )
    add_figure_placeholder(
        doc,
        "4.1",
        "GitHub Actions Multi-Trigger Workflow Dashboard Showing Successful Execution Runs",
        "Must display 'https://github.com/COS40007-2026-MinhHA10-Fall26/Mekong-flashdrought/actions' in the browser address bar.",
        "Take a screenshot of the GitHub Actions workflow dashboard showing consecutive green checkmarks across push, schedule, and dispatch triggers."
    )
    add_figure_placeholder(
        doc,
        "4.2",
        "Detailed Step-by-Step CI Runner Execution Logs (Drift Gate and Retraining Steps)",
        "Must display the specific GitHub Actions workflow run URL with job details in the browser address bar.",
        "Take a screenshot expanding the 'Monitor Data Drift' and 'Train Model' job steps in the GitHub Actions runner log."
    )
    add_figure_placeholder(
        doc,
        "4.3",
        "Centralized Artifact Archival Panel (artifacts/ and reports/ Bundles)",
        "Must display the Artifacts section at the bottom of the GitHub Actions run summary page with the browser address bar.",
        "Take a screenshot showing the downloadable build artifacts ('studio-artifacts', 'monitoring-reports') uploaded by actions/upload-artifact@v4."
    )

    # ==========================================
    # CHAPTER 5: MANAGEMENT (KEPT AS TEMPLATE!)
    # ==========================================
    add_ch_head("5", "Agile Project Management and Collaborative Workflow", "Use of Project Management Tool (8 Points)")
    
    add_management_guidance(
        doc,
        "THIS SECTION IS RESERVED FOR PROJECT MANAGER (Thanh Hung Pham). "
        "Please fill in subsections 5.1, 5.2, and 5.3 below with your Jira Scrum details, user stories, and backlog burndown results, "
        "and paste the Jira screenshots into Figure 5.1 and Figure 5.2 frames."
    )

    add_sub_head("5.1", "Jira Scrum Framework, Sprint Lifecycle, and Project Hierarchy")
    add_justified_body(
        doc,
        "[ Project Manager to elaborate: Detail the Jira Software Scrum workspace (https://mekong-flashdrought.atlassian.net/jira/software/projects/SCRUM/boards/1), "
        "the 2-week sprint cadence, definition of done, and project epics E1 through E5. ]"
    )

    add_sub_head("5.2", "User Story Decomposition and Work Breakdown Structure")
    add_justified_body(
        doc,
        "The project work was systematically decomposed into agile epics, user stories, and technical subtasks allocated across all team members, as summarized in Table 5.1."
    )

    # Table 5.1 Jira Stories Skeleton
    tbl_j = doc.add_table(rows=6, cols=5)
    for i, h in enumerate(["Issue Key", "User Story / Technical Task Summary", "Assignee", "Story Points", "Sprint Status"]):
        tbl_j.cell(0, i).paragraphs[0].text = h
    
    j_data = [
        ["US1 · SCRUM-10", "As a provincial agriculture officer, I want reliable 7-day flash-drought probabilities to warn farmers", "Minh Doan Hoang Huynh", "8", "Done"],
        ["SCRUM-17/18", "Implement 4-stage flash drought percentile label rule and El Niño / dry-season sanity check", "Minh Doan Hoang Huynh", "5", "Done"],
        ["SCRUM-24/25", "Model regularization, isotonic probability calibration, and validation threshold optimization", "Minh Doan Hoang Huynh", "8", "Done"],
        ["US2 · SCRUM-13", "As a researcher, I want data, code, and models versioned, tested, and monitored for drift", "David Le", "8", "Done"],
        ["SCRUM-32/34", "Setup GitHub Actions multi-trigger CI/CD pipeline, DVC DagsHub remote, and automated retraining", "David Le", "8", "Done"]
    ]
    for r_idx, r_vals in enumerate(j_data, start=1):
        for c_idx, val in enumerate(r_vals):
            tbl_j.cell(r_idx, c_idx).paragraphs[0].text = val
    style_table(tbl_j, [1.2, 2.5, 1.4, 0.7, 0.7])

    p_j_cap = doc.add_paragraph()
    p_j_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_j_cap.paragraph_format.space_before = Pt(2)
    p_j_cap.paragraph_format.space_after = Pt(8)
    rjcap = p_j_cap.add_run("Table 5.1: Work Breakdown Structure and User Story Decomposition on Jira Board")
    rjcap.italic = True
    rjcap.font.size = Pt(8.5)
    rjcap.font.color.rgb = RGBColor(0x33, 0x41, 0x55)

    add_sub_head("5.3", "Sprint Execution, Cleared Backlog, and Burndown Velocity Analytics")
    add_justified_body(
        doc,
        "[ Project Manager to elaborate: Describe sprint ceremonies, daily standups, backlog grooming, workflow transitions "
        "(Backlog -> To Do -> In Progress -> Code Review -> Done), and final velocity burndown results. ]"
    )
    add_figure_placeholder(
        doc,
        "5.1",
        "Jira Active Sprint Scrum Board with Tasks Successfully Cleared into 'Done' Column",
        "Must display 'https://mekong-flashdrought.atlassian.net/jira/software/projects/SCRUM/boards/1' in the browser address bar.",
        "Take a screenshot of the Jira Scrum Board showing active user stories and subtasks moved to 'Done' across all team members."
    )
    add_figure_placeholder(
        doc,
        "5.2",
        "Jira Product Backlog View Demonstrating Cleared Sprints and Upcoming Releases",
        "Must display the Jira Backlog view with the browser address bar showing the workspace URL.",
        "Take a screenshot of the Jira Backlog view demonstrating completed sprint issues and planned milestones."
    )

    # ==========================================
    # CHAPTER 6: MODEL & DRIFT (CONCISE, JUSTIFIED & CLEAN MATH)
    # ==========================================
    add_ch_head("6", "Model Performance Evaluation and System Drift Diagnostics", "Report Completeness & Professionalism (4 Points)")
    
    add_justified_body(
        doc,
        "This chapter documents the algorithmic improvements in 'model.py', the mathematical formulation of data drift in 'monitor.py', "
        "and our structural compliance with Studio Activity 9 centralized artifact storage."
    )

    add_sub_head("6.1", "Centralized Artifact and Directory Architecture Standard")
    add_justified_body(
        doc,
        "All pipeline outputs conform to the Studio Activity 9 directory hierarchy: "
        "\n• 'artifacts/models/lightgbm_model.joblib': Serialized LightGBM booster, Isotonic Calibrator, and optimal threshold; "
        "\n• 'artifacts/preprocessing/feature_columns.json': Canonical list of 36 engineered meteorological predictors; "
        "\n• 'artifacts/metrics/evaluation_metrics.json' & 'monitoring_metrics.json': Machine-readable evaluation and drift metrics; "
        "\n• 'artifacts/metadata/': Version tags ('model_version.txt', 'data_version.txt') and retraining timestamps ('last_retrain.txt'); and "
        "\n• 'reports/': Statistical drift reports ('drift_report.json'), visual dashboards ('drift_summary.png'), and audit logs ('monitoring/logs/')."
    )

    add_sub_head("6.2", "Model Regularization, Probability Calibration, and Skill Score Gains")
    add_justified_body(
        doc,
        "The legacy baseline model suffered from an operational false negative rate of 90.7% (POD = 0.0932) on the test set (2019–2025) "
        "due to an arbitrary threshold (th = 0.15) and tree over-specialization on ENSO indices. "
        "We optimized the model by: (1) Constraining tree depth (max_depth=3, num_leaves=7, colsample_bytree=0.5) to focus on local soil moisture deficits; "
        "(2) Tuning the decision threshold on validation data (2015–2018) to tau* = 0.0424 to maximize the Critical Success Index (CSI); and "
        "(3) Calibrating output probabilities via non-parametric Isotonic Regression. "
        "As shown in Table 6.1 and Figure 6.0, this delivered a 3.3x increase in detected onsets (POD = 0.3051) and achieved positive Brier Skill (+0.0044) "
        "with an ultra-fast execution time of 1.49 seconds."
    )

    # Embedded Benchmark Bar Chart
    bar_chart = os.path.join(FIG_DIR, "model_benchmark_bars.png")
    add_embedded_image(doc, bar_chart, "6.0", "Benchmark Comparison: Legacy Baseline vs. Optimized Production Model on Test Set")

    # Table 6.1 Benchmark Data
    tbl_b = doc.add_table(rows=10, cols=4)
    for i, h in enumerate(["Evaluation Metric", "Legacy Baseline Model", "Optimized Production Model", "Operational Impact"]):
        tbl_b.cell(0, i).paragraphs[0].text = h
    
    b_data = [
        ["ROC-AUC Score", "0.8815", "0.9039 (Val: 0.9145)", "Exceeds 0.90 discrimination threshold"],
        ["PR-AUC (Average Precision)", "0.0694", "0.0664", "Nearly 10x higher than empirical base rate (0.68%)"],
        ["Probability of Detection (POD / Recall)", "0.0932 (11/118 onsets)", "0.3051 (36/118 onsets)", "3.3x surge in detected flash drought events"],
        ["Advisory Tier Detection (th >= 0.010)", "Not Supported", "55.1% (65/118 onsets)", "Captures > 50% of events at 7-day lead time"],
        ["Critical Success Index (CSI / Threat)", "0.0468", "0.0716", "+53.0% operational threat skill gain"],
        ["Harmonic F1-Score", "0.0894", "0.1336", "+49.4% harmonic balance improvement"],
        ["Calibrated Brier Score Loss", "0.00840", "0.00673", "Outperforms Climatology Reference (0.00676)"],
        ["Brier Skill Score (BSS vs Clim)", "Negative Skill", "+0.0044", "Positive probabilistic forecast skill"],
        ["Pipeline Training Latency", "~1.50s", "1.49s", "Ultra-fast execution on GitHub Actions runner"]
    ]
    for r_idx, r_vals in enumerate(b_data, start=1):
        for c_idx, val in enumerate(r_vals):
            tbl_b.cell(r_idx, c_idx).paragraphs[0].text = val
    style_table(tbl_b, [2.0, 1.4, 1.5, 1.6])

    p_b_cap = doc.add_paragraph()
    p_b_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_b_cap.paragraph_format.space_before = Pt(2)
    p_b_cap.paragraph_format.space_after = Pt(8)
    rbcap = p_b_cap.add_run("Table 6.1: Empirical Performance Benchmark Comparison on Test Set (2019–2025)")
    rbcap.italic = True
    rbcap.font.size = Pt(8.5)
    rbcap.font.color.rgb = RGBColor(0x33, 0x41, 0x55)

    add_figure_placeholder(
        doc,
        "6.1",
        "Diagnostic Model Evaluation Quad-Panel (model_results.png)",
        "Generated directly by model.py and saved in repository root.",
        "Insert the generated 'model_results.png' figure showing ROC/PR curves, reliability diagram, threshold sweep, and cumulative gains."
    )

    add_sub_head("6.3", "Statistical Data Drift Monitoring Formulation and Validation")
    add_justified_body(
        doc,
        "Continuous monitoring in 'monitor.py' evaluates input distribution shifts using two complementary statistical tests: "
        "Population Stability Index (PSI) and the Two-Sample Kolmogorov-Smirnov (KS) test."
    )

    # Mathematical Formula 1: PSI
    add_math_formula(
        doc,
        "PSI = sum_{i=1}^{k} [ (Actual_i - Expected_i) * ln(Actual_i / Expected_i) ]",
        {
            "Actual_i": "Observed empirical frequency in decile bin i for incoming operational stream (latest_batch.parquet)",
            "Expected_i": "Reference frequency in decile bin i derived from baseline training corpus (2000–2014, 37,026 samples)",
            "k = 10": "Fixed decile binning partition across continuous meteorological distributions"
        }
    )

    # Mathematical Formula 2: KS-test
    add_math_formula(
        doc,
        "D = sup_x | F_1(x) - F_2(x) |",
        {
            "D": "Kolmogorov-Smirnov supremum distance between cumulative distributions F1 and F2",
            "alpha = 0.01": "Statistical significance threshold rejecting the null hypothesis of identical distributions"
        }
    )

    add_justified_body(
        doc,
        "Operational alerting enforces a 3-tier policy: PSI < 0.10 indicates 'NO_DRIFT'; 0.10 <= PSI < 0.25 logs a 'MODERATE_DRIFT' warning; "
        "and PSI >= 0.25 triggers 'SIGNIFICANT_DRIFT', setting 'retrain_required = True' in CI/CD. "
        "Testing on prospective batch 'batch_2026_demo.csv' detected significant temperature drift (t2m_c PSI = 0.5073) and ENSO shift (oni_lag1 PSI = 11.58), "
        "confirming that the monitoring gatekeeper autonomously initiates pipeline retraining."
    )
    add_figure_placeholder(
        doc,
        "6.2",
        "Population Stability Index (PSI) Feature Drift Summary Chart (reports/drift_summary.png)",
        "Generated directly by monitor.py and saved in reports/ directory.",
        "Insert the generated 'reports/drift_summary.png' horizontal bar chart displaying top feature PSIs with Warning (0.10) and Critical (0.25) threshold markers."
    )

    # ==========================================
    # CHAPTER 7: CONTRIBUTION (KEPT AS TEMPLATE!)
    # ==========================================
    add_ch_head("7", "Workload Distribution and Individual Contribution Statements", "Contribution (6 Points)")
    
    add_management_guidance(
        doc,
        "THIS SECTION IS A BLANK TEMPLATE FOR TEAM MEMBERS. "
        "Please confirm the workload percentages in Table 7.1, have each student author their personal contribution statement in Section 7.2, "
        "and sign the consensus block in Section 7.3."
    )

    add_sub_head("7.1", "Workload Equity Breakdown Matrix")
    
    # Table 7.1 Contribution Template
    tbl_ct = doc.add_table(rows=4, cols=5)
    for i, h in enumerate(["Team Member", "Student ID", "Engineering Role", "Deliverables & PRs", "Workload %"]):
        tbl_ct.cell(0, i).paragraphs[0].text = h
    
    ct_data = [
        ["Thanh Hung Pham", "104773186", "Project Manager / Scrum Master", "Jira sprint ceremonies, backlog grooming, system blueprint consistency, report coordination", "33.3%"],
        ["Minh Doan Hoang Huynh", "104777308", "AI/ML Engineer", "model.py optimization, monitor.py drift detection, calibration, Studio 9 artifacts, PR #2 author", "33.3%"],
        ["Tien Dung Le (David)", "104977412", "DevOps / MLOps Engineer", "GitHub Actions workflows (train.yml), DVC DagsHub remote, PR #1 and PR #3 author & review", "33.3%"]
    ]
    for r_idx, r_vals in enumerate(ct_data, start=1):
        for c_idx, val in enumerate(r_vals):
            tbl_ct.cell(r_idx, c_idx).paragraphs[0].text = val
    style_table(tbl_ct, [1.4, 1.1, 1.8, 1.6, 0.6])

    p_ct_cap = doc.add_paragraph()
    p_ct_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_ct_cap.paragraph_format.space_before = Pt(2)
    p_ct_cap.paragraph_format.space_after = Pt(8)
    rctcap = p_ct_cap.add_run("Table 7.1: Group 5 Workload Equity and Technical Deliverables Distribution Matrix")
    rctcap.italic = True
    rctcap.font.size = Pt(8.5)
    rctcap.font.color.rgb = RGBColor(0x33, 0x41, 0x55)

    add_sub_head("7.2", "Individual Narrative Statements of Engineering Contributions")
    
    def add_stmt_placeholder(name, role):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(2)
        rn = p.add_run(f"Individual Statement: {name} ({role})")
        rn.bold = True
        rn.font.size = Pt(10)
        rn.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)
        
        pe = doc.add_paragraph()
        pe.paragraph_format.space_after = Pt(6)
        rent = pe.add_run(f"[ {name} to insert personal narrative statement here (approx. 100–150 words) detailing specific contributions, authored files, and peer reviews. ]")
        rent.italic = True
        rent.font.size = Pt(9.0)
        rent.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)

    add_stmt_placeholder("Thanh Hung Pham", "Management – Project Manager / Scrum Master")
    add_stmt_placeholder("Minh Doan Hoang Huynh", "AI/ML Engineer")
    add_stmt_placeholder("Tien Dung Le (David)", "DevOps / MLOps Engineer")

    add_sub_head("7.3", "Team Collaboration Agreement and Consensus Sign-Off")
    add_justified_body(
        doc,
        "We, the undersigned members of Group 5 (Team Mekong), formally declare that the workload distribution documented above is fair, balanced, and equitable. "
        "Each member has contributed meaningfully to the conceptualization, software engineering, testing, and documentation of this submission in accordance with "
        "Swinburne University of Technology academic integrity guidelines."
    )
    
    tbl_s = doc.add_table(rows=4, cols=4)
    for i, h in enumerate(["Member Name", "Assigned Role", "Workload Confirmation", "Signature / Date"]):
        tbl_s.cell(0, i).paragraphs[0].text = h
    
    s_data = [
        ["Thanh Hung Pham", "Project Manager / Scrum Master", "Confirmed (33.3%)", "[ Signed / Date ]"],
        ["Minh Doan Hoang Huynh", "AI/ML Engineer", "Confirmed (33.3%)", "[ Signed / Date ]"],
        ["Tien Dung Le (David)", "DevOps / MLOps Engineer", "Confirmed (33.3%)", "[ Signed / Date ]"]
    ]
    for r_idx, r_vals in enumerate(s_data, start=1):
        for c_idx, val in enumerate(r_vals):
            tbl_s.cell(r_idx, c_idx).paragraphs[0].text = val
    style_table(tbl_s, [1.8, 1.8, 1.4, 1.5])

    # ==========================================
    # APPENDIX (KEPT AS TEMPLATE!)
    # ==========================================
    doc.add_page_break()
    p_ap = doc.add_paragraph()
    p_ap.paragraph_format.space_before = Pt(14)
    p_ap.paragraph_format.space_after = Pt(4)
    rap = p_ap.add_run("Appendix: Presentation Live Demo Protocol and Quality Assurance Audit")
    rap.bold = True
    rap.font.name = "Calibri"
    rap.font.size = Pt(14)
    rap.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)

    add_management_guidance(
        doc,
        "THIS APPENDIX IS A TEMPLATE GUIDE FOR THE PRESENTATION LIVE DEMO. "
        "Use this runbook to conduct the live demo during your presentation, and refer to the QA audit table below."
    )

    p_dp = doc.add_paragraph()
    p_dp.paragraph_format.space_before = Pt(6)
    rdpt = p_dp.add_run("Live Presentation Demonstration Runbook (Step-by-Step Protocol):\n")
    rdpt.bold = True
    rdpt.font.size = Pt(10.5)
    rdpt.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)

    demo_steps = [
        ("Step 1: Ingestion Trigger", "Demonstrate pushing a new monthly batch CSV into 'data/new_data/' (using 'batch_2026_demo.csv' containing 408 rows) or clicking 'Run workflow' in GitHub Actions."),
        ("Step 2: Runner Execution", "Open the GitHub Actions tab (showing the repository address bar), highlighting the workflow starting and executing DVC data pulling and batch validation."),
        ("Step 3: Drift Gatekeeper Observation", "Inspect runner logs for 'monitor.py' showing feature PSIs and confirming that temperature drift (PSI >= 0.25) sets 'retrain_required = true'."),
        ("Step 4: Model Retraining & Artifact Download", "Observe the runner executing model retraining, updating isotonic calibration, passing pytest checks, and uploading fresh artifacts for download.")
    ]
    for s_title, s_desc in demo_steps:
        ps = doc.add_paragraph()
        ps.paragraph_format.space_before = Pt(1)
        ps.paragraph_format.space_after = Pt(3)
        rst = ps.add_run(f"• {s_title}: ")
        rst.bold = True
        rst.font.size = Pt(9.5)
        rst.font.color.rgb = RGBColor(0x33, 0x41, 0x55)
        rsd = ps.add_run(s_desc)
        rsd.font.size = Pt(9.5)
        rsd.font.color.rgb = RGBColor(0x47, 0x55, 0x69)

    p_qa = doc.add_paragraph()
    p_qa.paragraph_format.space_before = Pt(8)
    p_qa.paragraph_format.space_after = Pt(3)
    rqat = p_qa.add_run("Automated Regression Test Suite and Code Quality Compliance Audit:")
    rqat.bold = True
    rqat.font.size = Pt(10.5)
    rqat.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)

    tbl_qa = doc.add_table(rows=4, cols=4)
    for i, h in enumerate(["Quality Assurance Dimension", "Verification Tool", "Scope & Target Files", "Execution Outcome"]):
        tbl_qa.cell(0, i).paragraphs[0].text = h
    
    qa_data = [
        ["MLOps Unit & Regression Testing", "pytest v8.3.5", "tests/ (data quality, leakage, labels, drift)", "7 Passed in 6.74s (100% Passing)"],
        ["Static Code Analysis & Linting", "Ruff linter v0.8", "model.py, monitor.py, preprocess_new_data.py", "0 Errors / 0 Warnings (PEP 8 Compliant)"],
        ["Pipeline Execution Latency", "Python time profiler", "Preprocess (0.35s) + Monitor (0.58s) + Train (1.49s)", "2.42s total pipeline execution time"]
    ]
    for r_idx, r_vals in enumerate(qa_data, start=1):
        for c_idx, val in enumerate(r_vals):
            tbl_qa.cell(r_idx, c_idx).paragraphs[0].text = val
    style_table(tbl_qa, [1.8, 1.4, 2.0, 1.3])

    # Save to all target paths
    target_paths = [
        r"F:\Downloads\TASK3_FINAL_REPORT_TEMPLATE.docx",
        r"F:\Downloads\ai_ml\docs\reports\TASK3_FINAL_REPORT_TEMPLATE.docx",
        r"F:\Downloads\ai_ml\docs\reports\TASK3_FINAL_REPORT.docx"
    ]
    for path in target_paths:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        doc.save(path)
        print(f"SUCCESS: Updated {path}")

if __name__ == "__main__":
    update_document()
