"""
Generator Script: Pure Academic Report Template (.docx)
Unit: COS40007 Artificial Intelligence for Engineering - Swinburne University of Technology
Project: Machine Learning-Based Flash Drought Onset Prediction in the Mekong Delta
Output: docs/reports/TASK3_FINAL_REPORT_TEMPLATE.docx
"""

import os
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

def set_cell_shading(cell, color_hex):
    """Set background color of a table cell."""
    shading_elm = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{color_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading_elm)

def set_cell_margins(cell, top=120, bottom=120, left=160, right=160):
    """Set inner padding for a table cell (in twips, 20 twips = 1 pt)."""
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        f'</w:tcMar>'
    )
    cell._tc.get_or_add_tcPr().append(tcMar)

def set_callout_box_borders(cell, border_color="1B365D", fill_color="F0F4F8"):
    """Format a single-cell table as an executive callout box with a thick left border."""
    set_cell_shading(cell, fill_color)
    set_cell_margins(cell, top=140, bottom=140, left=200, right=180)
    tcBorders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:top w:val="none"/>'
        f'<w:left w:val="single" w:sz="36" w:space="0" w:color="{border_color}"/>'
        f'<w:bottom w:val="none"/>'
        f'<w:right w:val="none"/>'
        f'</w:tcBorders>'
    )
    cell._tc.get_or_add_tcPr().append(tcBorders)

def set_figure_frame_borders(cell, border_color="BDC3C7", fill_color="F9FAFB"):
    """Format a cell as a dashed placeholder box for figure/screenshot insertion."""
    set_cell_shading(cell, fill_color)
    set_cell_margins(cell, top=240, bottom=240, left=240, right=240)
    tcBorders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:top w:val="dashed" w:sz="12" w:space="0" w:color="{border_color}"/>'
        f'<w:left w:val="dashed" w:sz="12" w:space="0" w:color="{border_color}"/>'
        f'<w:bottom w:val="dashed" w:sz="12" w:space="0" w:color="{border_color}"/>'
        f'<w:right w:val="dashed" w:sz="12" w:space="0" w:color="{border_color}"/>'
        f'</w:tcBorders>'
    )
    cell._tc.get_or_add_tcPr().append(tcBorders)

def add_guidance_box(doc, instruction_text):
    """Add a styled instruction box advising the team what to write."""
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    tbl.columns[0].width = Inches(6.5)
    cell = tbl.cell(0, 0)
    set_callout_box_borders(cell, border_color="1B365D", fill_color="F0F4F8")
    
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.15
    run_icon = p.add_run("GUIDANCE & INSTRUCTIONS: ")
    run_icon.bold = True
    run_icon.font.name = "Calibri"
    run_icon.font.size = Pt(9.5)
    run_icon.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)
    
    run_body = p.add_run(instruction_text)
    run_body.italic = True
    run_body.font.name = "Calibri"
    run_body.font.size = Pt(9.5)
    run_body.font.color.rgb = RGBColor(0x33, 0x41, 0x55)
    
    p_spacer = doc.add_paragraph()
    p_spacer.paragraph_format.space_before = Pt(0)
    p_spacer.paragraph_format.space_after = Pt(4)

def add_figure_placeholder(doc, fig_number, fig_title, address_bar_guideline, specific_prompt):
    """Add a styled dashed box for screenshot insertion, complete with address bar requirements."""
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    tbl.columns[0].width = Inches(6.5)
    cell = tbl.cell(0, 0)
    set_figure_frame_borders(cell, border_color="94A3B8", fill_color="F8FAFC")
    
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(4)
    run_lbl = p.add_run("[ INSERT SCREENSHOT / FIGURE HERE ]\n")
    run_lbl.bold = True
    run_lbl.font.name = "Calibri"
    run_lbl.font.size = Pt(11)
    run_lbl.font.color.rgb = RGBColor(0x47, 0x55, 0x69)
    
    p2 = cell.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p2.paragraph_format.space_before = Pt(2)
    p2.paragraph_format.space_after = Pt(2)
    run_prompt = p2.add_run(specific_prompt + "\n")
    run_prompt.font.name = "Calibri"
    run_prompt.font.size = Pt(9.5)
    run_prompt.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)
    
    p3 = cell.add_paragraph()
    p3.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p3.paragraph_format.space_before = Pt(2)
    p3.paragraph_format.space_after = Pt(6)
    run_addr_lbl = p3.add_run("MANDATORY ADDRESS BAR REQUIREMENT: ")
    run_addr_lbl.bold = True
    run_addr_lbl.font.name = "Calibri"
    run_addr_lbl.font.size = Pt(9.0)
    run_addr_lbl.font.color.rgb = RGBColor(0xC8, 0x10, 0x2E)
    
    run_addr = p3.add_run(address_bar_guideline)
    run_addr.italic = True
    run_addr.font.name = "Calibri"
    run_addr.font.size = Pt(9.0)
    run_addr.font.color.rgb = RGBColor(0x99, 0x1B, 0x1B)
    
    # Caption below the frame
    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(4)
    p_cap.paragraph_format.space_after = Pt(10)
    run_cap_lbl = p_cap.add_run(f"Figure {fig_number}: ")
    run_cap_lbl.bold = True
    run_cap_lbl.font.name = "Calibri"
    run_cap_lbl.font.size = Pt(10)
    run_cap_lbl.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)
    
    run_cap_text = p_cap.add_run(fig_title)
    run_cap_text.italic = True
    run_cap_text.font.name = "Calibri"
    run_cap_text.font.size = Pt(10)
    run_cap_text.font.color.rgb = RGBColor(0x33, 0x41, 0x55)

def style_table_headers_and_borders(tbl, col_widths=None):
    """Style a table with executive navy header, padding, and subtle gridlines."""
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
                set_cell_margins(cell, top=140, bottom=140, left=140, right=140)
                for p in cell.paragraphs:
                    p.paragraph_format.space_before = Pt(2)
                    p.paragraph_format.space_after = Pt(2)
                    for r in p.runs:
                        r.bold = True
                        r.font.name = "Calibri"
                        r.font.size = Pt(10)
                        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            else:
                fill_color = "F8FAFC" if row_idx % 2 == 1 else "FFFFFF"
                set_cell_shading(cell, fill_color)
                set_cell_margins(cell, top=100, bottom=100, left=140, right=140)
                for p in cell.paragraphs:
                    p.paragraph_format.space_before = Pt(2)
                    p.paragraph_format.space_after = Pt(2)
                    for r in p.runs:
                        r.font.name = "Calibri"
                        r.font.size = Pt(9.5)
                        r.font.color.rgb = RGBColor(0x33, 0x41, 0x55)

def build_pure_template():
    doc = Document()
    
    # Page Setup: Letter / A4, 1-inch margins
    sections = doc.sections
    for s in sections:
        s.top_margin = Inches(1.0)
        s.bottom_margin = Inches(1.0)
        s.left_margin = Inches(1.0)
        s.right_margin = Inches(1.0)
        s.page_width = Inches(8.5)
        s.page_height = Inches(11.0)
        
        # Header / Footer
        header = s.header
        hp = header.paragraphs[0]
        hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hrun = hp.add_run("COS40007 Artificial Intelligence for Engineering | Group 5")
        hrun.font.name = "Calibri"
        hrun.font.size = Pt(8.5)
        hrun.font.color.rgb = RGBColor(0x94, 0xA3, 0xB8)
        
        footer = s.footer
        fp = footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        frun = fp.add_run("Applied Project Task 3: Scaling & Monitoring AI Systems — Final Technical Report")
        frun.font.name = "Calibri"
        frun.font.size = Pt(8.5)
        frun.font.color.rgb = RGBColor(0x94, 0xA3, 0xB8)

    # Base Normal Style
    normal_style = doc.styles['Normal']
    normal_style.font.name = 'Calibri'
    normal_style.font.size = Pt(11)
    normal_style.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)
    normal_style.paragraph_format.line_spacing = 1.15
    normal_style.paragraph_format.space_after = Pt(6)

    # ==========================================
    # PRELIMINARY PAGES: COVER PAGE
    # ==========================================
    p_inst = doc.add_paragraph()
    p_inst.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r_inst = p_inst.add_run("SWINBURNE UNIVERSITY OF TECHNOLOGY\nSchool of Science, Computing and Engineering Technologies")
    r_inst.bold = True
    r_inst.font.size = Pt(10)
    r_inst.font.color.rgb = RGBColor(0xC8, 0x10, 0x2E) # Swinburne Red

    p_spacer = doc.add_paragraph()
    p_spacer.paragraph_format.space_before = Pt(24)

    p_title = doc.add_paragraph()
    p_title.paragraph_format.space_after = Pt(4)
    r_unit = p_title.add_run("COS40007 Artificial Intelligence for Engineering\n")
    r_unit.font.size = Pt(14)
    r_unit.bold = True
    r_unit.font.color.rgb = RGBColor(0x47, 0x55, 0x69)
    
    r_main_title = p_title.add_run("Applied Project Task 3: Scaling & Monitoring AI Systems\n")
    r_main_title.font.size = Pt(22)
    r_main_title.bold = True
    r_main_title.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D) # Navy
    
    r_sub = p_title.add_run("Project: Machine Learning-Based Flash Drought Onset Prediction in the Mekong Delta Using Open Gridded Climate Data")
    r_sub.font.size = Pt(12)
    r_sub.italic = True
    r_sub.font.color.rgb = RGBColor(0x33, 0x41, 0x55)

    p_rule = doc.add_paragraph()
    p_rule.paragraph_format.space_before = Pt(8)
    p_rule.paragraph_format.space_after = Pt(20)
    r_rule = p_rule.add_run("—" * 55)
    r_rule.font.color.rgb = RGBColor(0xCB, 0xD5, 0xE1)

    # Assessment & Group Metadata Block
    p_meta = doc.add_paragraph()
    p_meta.paragraph_format.space_after = Pt(12)
    
    def add_meta_line(label, val):
        r1 = p_meta.add_run(f"{label}: ")
        r1.bold = True
        r1.font.size = Pt(10)
        r1.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)
        r2 = p_meta.add_run(f"{val}\n")
        r2.font.size = Pt(10)
        r2.font.color.rgb = RGBColor(0x33, 0x41, 0x55)

    add_meta_line("Assessment Title", "Applied Project Task 3 — Scaling & Monitoring AI Systems (Studio 9 Integration)")
    add_meta_line("Assessment Weight", "50 Points (Total Submission)")
    add_meta_line("Submission Date", "26 November 2026 (Due 23:59)")
    add_meta_line("Studio Session & Group", "Studio Session No.: 5 | Group No.: 5")
    add_meta_line("GitHub Repository URL", "https://github.com/COS40007-2026-MinhHA10-Fall26/Mekong-flashdrought")
    add_meta_line("Jira Scrum Board URL", "https://mekong-flashdrought.atlassian.net/jira/software/projects/SCRUM/boards/1")
    add_meta_line("Confluence Space URL", "https://mekong-flashdrought.atlassian.net/wiki/spaces/MFD/overview")

    # Group Members Table
    p_tbl_lbl = doc.add_paragraph()
    p_tbl_lbl.paragraph_format.space_before = Pt(8)
    p_tbl_lbl.paragraph_format.space_after = Pt(4)
    r_tlabel = p_tbl_lbl.add_run("Group 5 Student Roster & Engineering Role Allocation:")
    r_tlabel.bold = True
    r_tlabel.font.size = Pt(10.5)
    r_tlabel.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)

    tbl_team = doc.add_table(rows=4, cols=4)
    team_headers = ["Student Name", "Student ID", "Engineering Role", "Agile User Story Key"]
    for i, h in enumerate(team_headers):
        tbl_team.cell(0, i).paragraphs[0].text = h
    
    team_data = [
        ["Thanh Hung Pham", "104773186", "Management – Project Manager / Scrum Master", "US3 · SCRUM-12"],
        ["Minh Doan Hoang Huynh", "104777308", "AI/ML Engineer", "US1 · SCRUM-10"],
        ["Tien Dung Le (David)", "104977412", "DevOps / MLOps Engineer", "US2 · SCRUM-13"]
    ]
    for row_idx, row_vals in enumerate(team_data, start=1):
        for col_idx, val in enumerate(row_vals):
            tbl_team.cell(row_idx, col_idx).paragraphs[0].text = val
    
    style_table_headers_and_borders(tbl_team, col_widths=[2.0, 1.2, 2.1, 1.2])

    doc.add_page_break()

    # ==========================================
    # PRELIMINARY PAGES: ACKNOWLEDGEMENT & NOTICE
    # ==========================================
    p_ack_title = doc.add_paragraph()
    p_ack_title.paragraph_format.space_before = Pt(12)
    p_ack_title.paragraph_format.space_after = Pt(8)
    r_ack = p_ack_title.add_run("Acknowledgement of Country")
    r_ack.bold = True
    r_ack.font.size = Pt(16)
    r_ack.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)

    p_ack_body = doc.add_paragraph()
    p_ack_body.paragraph_format.space_after = Pt(14)
    r_ack_txt = p_ack_body.add_run(
        "We respectfully acknowledge the Wurundjeri Woi-wurrung people of the Kulin Nation, "
        "the Traditional Custodians of the lands on which Swinburne University of Technology campuses stand at Hawthorn, "
        "and pay our respects to their Elders past, present, and emerging. We recognise and celebrate their enduring connection "
        "to the land, waters, skies, and community, and we extend this deep respect to all Aboriginal and Torres Strait Islander peoples."
    )
    r_ack_txt.font.size = Pt(10.5)
    r_ack_txt.italic = True
    r_ack_txt.font.color.rgb = RGBColor(0x33, 0x41, 0x55)

    add_guidance_box(
        doc,
        "The Acknowledgement of Country is a mandatory Australian academic criterion. "
        "The official institutional wording above satisfies the rubric requirement completely. "
        "You may insert the Australian Aboriginal and Torres Strait Islander flag insignia below if desired."
    )

    # University Copyright Notice Box
    tbl_warn = doc.add_table(rows=1, cols=1)
    tbl_warn.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_warn.columns[0].width = Inches(6.5)
    c_warn = tbl_warn.cell(0, 0)
    set_callout_box_borders(c_warn, border_color="C8102E", fill_color="FEF2F2")
    pw = c_warn.paragraphs[0]
    rw_title = pw.add_run("NOTICE CONCERNING ASSESSMENT MATERIAL\n")
    rw_title.bold = True
    rw_title.font.size = Pt(9.5)
    rw_title.font.color.rgb = RGBColor(0x99, 0x1B, 0x1B)
    rw_body = pw.add_run(
        "This engineering project report has been compiled for assessment in COS40007 Artificial Intelligence for Engineering "
        "in accordance with Swinburne academic integrity standards. All software implementations, continuous integration workflows, "
        "and data versioning artifacts reside within the group's verified GitHub repository."
    )
    rw_body.font.size = Pt(9.0)
    rw_body.font.color.rgb = RGBColor(0x7F, 0x1D, 0x1D)

    p_sp = doc.add_paragraph()
    p_sp.paragraph_format.space_before = Pt(12)

    # Executive Summary Heading
    p_es_title = doc.add_paragraph()
    p_es_title.paragraph_format.space_before = Pt(12)
    p_es_title.paragraph_format.space_after = Pt(8)
    r_es = p_es_title.add_run("Executive Summary")
    r_es.bold = True
    r_es.font.size = Pt(16)
    r_es.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)

    add_guidance_box(
        doc,
        "Write a concise executive summary (approx. 200–300 words) encapsulating the entire Task 3 engineering implementation. "
        "Synthesize: (1) The agro-meteorological challenge of predicting flash droughts in the Mekong Delta; "
        "(2) The transition from an ad-hoc local baseline to an automated MLOps continuous integration pipeline; "
        "(3) The three automated retraining trigger modalities (event-driven data push, weekly cron schedule, manual dispatch); "
        "(4) The continuous data drift monitoring system (PSI and KS-test gatekeeping); "
        "(5) The machine learning skill enhancements (regularization, threshold tuning, and isotonic calibration); "
        "and (6) Full compliance with Studio Activity 9 centralized artifact storage standards."
    )

    doc.add_page_break()

    # ==========================================
    # PRELIMINARY PAGES: TABLE OF CONTENTS
    # ==========================================
    p_toc_title = doc.add_paragraph()
    p_toc_title.paragraph_format.space_before = Pt(12)
    p_toc_title.paragraph_format.space_after = Pt(12)
    r_toc = p_toc_title.add_run("Table of Contents")
    r_toc.bold = True
    r_toc.font.size = Pt(16)
    r_toc.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)

    toc_items = [
        ("Cover Page & Student Roster", "Page i"),
        ("Acknowledgement of Country & Copyright Notice", "Page ii"),
        ("Executive Summary", "Page iii"),
        ("Table of Contents & List of Figures", "Page iv"),
        ("1. Automated Pipeline Retraining Architecture", "Page 1"),
        ("    1.1 Operational Retraining Rationale in Flash Drought Forecasting", "Page 1"),
        ("    1.2 Event-Driven Retraining Pipeline on Observational Data Ingestion", "Page 2"),
        ("    1.3 Chronological Retraining Cycle via Scheduled Execution", "Page 3"),
        ("    1.4 Operator-Driven Pipeline Invocation via Manual Dispatch", "Page 4"),
        ("2. Version Control Strategy and Semantic Commit Conventions", "Page 5"),
        ("    2.1 Semantic Commit Conventions and Message Standardization", "Page 5"),
        ("    2.2 Feature Branching Topology and Peer Review Protocol", "Page 6"),
        ("    2.3 Audit of Repository Commit History and Merged Pull Requests", "Page 7"),
        ("3. Data Version Control and Remote Storage Management", "Page 8"),
        ("    3.1 Large-Scale Meteorological Dataset Versioning Principles", "Page 8"),
        ("    3.2 S3-Compatible Remote Storage Architecture on DagsHub", "Page 9"),
        ("    3.3 Reproducible Pipeline Orchestration via DVC Pipeline DAG", "Page 10"),
        ("    3.4 Pipeline Execution, Data Synchronization, and Reproducibility Verification", "Page 11"),
        ("4. Continuous Integration and Continuous Delivery Workflow", "Page 12"),
        ("    4.1 GitHub Actions Workflow Architecture and Runner Configuration", "Page 12"),
        ("    4.2 Execution Lifecycle: Environment Provisioning, Drift Gating, and Training", "Page 13"),
        ("    4.3 Automated Verification, Execution Logs, and Artifact Storage", "Page 14"),
        ("5. Agile Project Management and Collaborative Workflow", "Page 15"),
        ("    5.1 Jira Scrum Framework, Sprint Lifecycle, and Project Hierarchy", "Page 15"),
        ("    5.2 User Story Decomposition and Work Breakdown Structure", "Page 16"),
        ("    5.3 Sprint Execution, Cleared Backlog, and Burndown Velocity Analytics", "Page 17"),
        ("6. Model Performance Evaluation and System Drift Diagnostics", "Page 18"),
        ("    6.1 Centralized Artifact and Directory Architecture Standard", "Page 18"),
        ("    6.2 Model Regularization, Probability Calibration, and Skill Score Gains", "Page 19"),
        ("    6.3 Statistical Data Drift Monitoring Formulation and Validation", "Page 21"),
        ("7. Workload Distribution and Individual Contribution Statements", "Page 23"),
        ("    7.1 Workload Equity Breakdown Matrix", "Page 23"),
        ("    7.2 Individual Narrative Statements of Engineering Contributions", "Page 24"),
        ("    7.3 Team Collaboration Agreement and Consensus Sign-Off", "Page 25"),
        ("Appendix: Presentation Live Demo Protocol and Quality Assurance Audit", "Page 26")
    ]

    tbl_toc = doc.add_table(rows=len(toc_items), cols=2)
    tbl_toc.alignment = WD_TABLE_ALIGNMENT.CENTER
    for idx, (item, pg) in enumerate(toc_items):
        cell_item = tbl_toc.cell(idx, 0)
        cell_pg = tbl_toc.cell(idx, 1)
        
        p_item = cell_item.paragraphs[0]
        p_item.paragraph_format.space_before = Pt(1)
        p_item.paragraph_format.space_after = Pt(1)
        r_i = p_item.add_run(item)
        r_i.font.name = "Calibri"
        r_i.font.size = Pt(9.5)
        if item.startswith("1.") or item.startswith("2.") or item.startswith("3.") or item.startswith("4.") or item.startswith("5.") or item.startswith("6.") or item.startswith("7.") or item.startswith("App"):
            r_i.bold = True
            r_i.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)
        else:
            r_i.font.color.rgb = RGBColor(0x47, 0x55, 0x69)
            
        p_pg = cell_pg.paragraphs[0]
        p_pg.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        p_pg.paragraph_format.space_before = Pt(1)
        p_pg.paragraph_format.space_after = Pt(1)
        r_p = p_pg.add_run(pg)
        r_p.font.name = "Calibri"
        r_p.font.size = Pt(9.0)
        r_p.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)

    style_table_headers_and_borders(tbl_toc, col_widths=[5.3, 1.2])

    p_toc_note = doc.add_paragraph()
    p_toc_note.paragraph_format.space_before = Pt(8)
    r_tn = p_toc_note.add_run("Note: In Microsoft Word, you can update this Table of Contents automatically before final PDF export by right-clicking the table and selecting 'Update Field', or by generating a dynamic Word TOC.")
    r_tn.font.size = Pt(8.5)
    r_tn.italic = True
    r_tn.font.color.rgb = RGBColor(0x94, 0xA3, 0xB8)

    doc.add_page_break()

    # Helper function for Chapter Headings
    def add_chapter_heading(num_str, title_str, rubric_pts_str):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(18)
        p.paragraph_format.space_after = Pt(2)
        r_num = p.add_run(f"{num_str}. {title_str}\n")
        r_num.bold = True
        r_num.font.name = "Calibri"
        r_num.font.size = Pt(16)
        r_num.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)
        
        p_sub = doc.add_paragraph()
        p_sub.paragraph_format.space_before = Pt(0)
        p_sub.paragraph_format.space_after = Pt(10)
        r_map = p_sub.add_run(f"Assessment Rubric Mapping: {rubric_pts_str}")
        r_map.bold = True
        r_map.font.size = Pt(9.5)
        r_map.font.color.rgb = RGBColor(0xC8, 0x10, 0x2E)

    def add_section_heading(sub_str, title_str):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(4)
        r = p.add_run(f"{sub_str} {title_str}")
        r.bold = True
        r.font.name = "Calibri"
        r.font.size = Pt(12.5)
        r.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)

    # ==========================================
    # CHAPTER 1: AUTOMATED RETRAINING TRIGGER
    # ==========================================
    add_chapter_heading("1", "Automated Pipeline Retraining Architecture", "Automated Retraining Trigger (8 Points)")
    add_guidance_box(
        doc,
        "CRITERION OBJECTIVE: Demonstrate that the retraining pipeline is fully automated across all three modalities: "
        "(1) On data push, (2) Scheduled (cron), and (3) Manual (workflow_dispatch). "
        "To achieve the 'Excellent' band (8/8 Pts), every subsection below must include detailed technical narrative "
        "and a screenshot of the GitHub Actions run logs showing the browser address bar."
    )

    add_section_heading("1.1", "Operational Retraining Rationale in Flash Drought Forecasting")
    add_guidance_box(
        doc,
        "Articulate why static models degrade in hydrological and climate systems. "
        "Explain: (a) Monthly publication delay of ERA5-Land reanalysis from the Copernicus Climate Data Store; "
        "(b) The rapid onset dynamics of flash droughts during the Mekong Delta dry season (November–April); "
        "and (c) Why seasonal updating and automated retraining prevent catastrophic model obsolescence."
    )

    add_section_heading("1.2", "Event-Driven Retraining Pipeline on Observational Data Ingestion")
    add_guidance_box(
        doc,
        "Document the push-based trigger mechanism. Detail: (a) The GitHub Actions event filter configuration in YAML "
        "(e.g., paths: ['data/**', 'data/processed/*.parquet']); (b) How uploading or pushing a new monthly batch "
        "automatically wakes up the CI runner; and (c) How data integrity checks are performed before model retraining."
    )
    add_figure_placeholder(
        doc,
        "1.1",
        "Automated GitHub Actions Pipeline Execution Triggered by Data Push Event",
        "Must display 'https://github.com/COS40007-2026-MinhHA10-Fall26/Mekong-flashdrought/actions/runs/...' in the browser address bar.",
        "Take a screenshot of the GitHub Actions run details page showing the trigger event 'push: paths data/**' and successful execution checkmarks."
    )

    add_section_heading("1.3", "Chronological Retraining Cycle via Scheduled Execution")
    add_guidance_box(
        doc,
        "Document the scheduled cron trigger. Detail: (a) The POSIX cron syntax utilized (e.g., '0 0 * * 1' for weekly retraining, "
        "or seasonal retraining every November prior to the Mekong dry season); and (b) The operational necessity of proactive scheduled checks."
    )
    add_figure_placeholder(
        doc,
        "1.2",
        "Scheduled Workflow Run Execution Log and Cron Schedule Configuration",
        "Must display the repository GitHub Actions workflow history with the browser address bar showing the group repository URL.",
        "Take a screenshot showing the workflow run triggered by 'schedule (cron)' in the GitHub Actions dashboard."
    )

    add_section_heading("1.4", "Operator-Driven Pipeline Invocation via Manual Dispatch")
    add_guidance_box(
        doc,
        "Document the manual trigger interface. Detail: (a) The workflow_dispatch directive in .github/workflows/train.yml; "
        "(b) Configurable inputs (e.g., force_retrain boolean, custom threshold parameters); and (c) Emergency meteorological intervention scenarios."
    )
    add_figure_placeholder(
        doc,
        "1.3",
        "Manual Pipeline Dispatch via GitHub Actions workflow_dispatch Interface",
        "Must display the 'Run workflow' dropdown dialogue on the GitHub repository with the browser address bar clearly visible.",
        "Take a screenshot showing the interactive 'Run workflow' modal with branch selection and inputs, plus the resulting triggered run."
    )

    # ==========================================
    # CHAPTER 2: COMMIT STRUCTURE
    # ==========================================
    add_chapter_heading("2", "Version Control Strategy and Semantic Commit Conventions", "Commit Structure (4 Points)")
    add_guidance_box(
        doc,
        "CRITERION OBJECTIVE: Demonstrate rigorous adherence to Semantic Versioning and Conventional Commits. "
        "To achieve 'Excellent' (4/4 Pts), show consistent semantic commit prefixes (feat, fix, docs, chore, test), "
        "descriptive body messages, clean branch lineages, and peer-reviewed Pull Requests with browser address bar verification."
    )

    add_section_heading("2.1", "Semantic Commit Conventions and Message Standardization")
    add_guidance_box(
        doc,
        "Explain the team's Conventional Commits standard. Define each semantic prefix used: "
        "'feat(model):' for algorithm enhancements, 'feat(mlops):' for monitoring and pipelines, 'docs(pr):' for templates and handoffs, "
        "'fix(model):' for bug repairs, 'test:' for unit tests, and 'chore:' for environment configuration."
    )

    add_section_heading("2.2", "Feature Branching Topology and Peer Review Protocol")
    add_guidance_box(
        doc,
        "Describe the GitFlow branching strategy: protected 'main' branch, isolated feature branches "
        "(e.g., feat/model-optimization, feat/automated-training-pipeline), branch protection rules, "
        "and mandatory peer review before merging Pull Requests."
    )

    add_section_heading("2.3", "Audit of Repository Commit History and Merged Pull Requests")
    add_guidance_box(
        doc,
        "Provide a concrete tabular audit of recent task commits. Insert commit hashes, author names, dates, "
        "and semantic messages into Table 2.1 below, followed by screenshots of the commit log and merged PRs."
    )

    # Table 2.1 Commit Table Skeleton
    tbl_commits = doc.add_table(rows=6, cols=5)
    c_headers = ["Commit Hash", "Author", "Semantic Commit Message", "Component Scope", "Date"]
    for i, h in enumerate(c_headers):
        tbl_commits.cell(0, i).paragraphs[0].text = h
    
    commit_placeholders = [
        ["869b9f7", "Minh Doan Hoang Huynh", "Merge pull request #2 from feat/model-optimization into main", "Merge Lineage", "[Date]"],
        ["ab6741d", "Minh Doan Hoang Huynh", "docs(pr): translate Pull Request template and handoff guide to 100% academic English", "Documentation", "[Date]"],
        ["01dcac7", "Minh Doan Hoang Huynh", "feat(mlops): implement automated data drift monitoring and export Studio 9 artifacts", "MLOps / Drift", "[Date]"],
        ["c33649f", "Minh Doan Hoang Huynh", "feat(model): regularize LightGBM, integrate validation threshold tuning & isotonic calibration", "ML Algorithm", "[Date]"],
        ["f18a5b2", "David Le", "Merge pull request #1 from feat/automated-training-pipeline into main", "CI/CD Pipeline", "[Date]"]
    ]
    for r_idx, r_vals in enumerate(commit_placeholders, start=1):
        for c_idx, val in enumerate(r_vals):
            tbl_commits.cell(r_idx, c_idx).paragraphs[0].text = val
    
    style_table_headers_and_borders(tbl_commits, col_widths=[1.1, 1.5, 2.3, 1.0, 0.6])

    p_tbl2_cap = doc.add_paragraph()
    p_tbl2_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_tbl2_cap.paragraph_format.space_before = Pt(3)
    p_tbl2_cap.paragraph_format.space_after = Pt(10)
    r2c = p_tbl2_cap.add_run("Table 2.1: Audit of Task Commits and Merged Pull Requests in the Mekong Flash Drought Repository")
    r2c.italic = True
    r2c.font.size = Pt(9.5)
    r2c.font.color.rgb = RGBColor(0x33, 0x41, 0x55)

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
    # CHAPTER 3: DVC USAGE
    # ==========================================
    add_chapter_heading("3", "Data Version Control and Remote Storage Management", "DVC Usage (8 Points)")
    add_guidance_box(
        doc,
        "CRITERION OBJECTIVE: Demonstrate full DVC pipeline implementation with remote cloud storage. "
        "To achieve 'Excellent' (8/8 Pts), document: (1) Dataset tracking outside Git, (2) DagsHub remote configuration, "
        "(3) The multi-stage dvc.yaml pipeline DAG, and (4) CLI reproduction commands (dvc repro, dvc push, dvc pull)."
    )

    add_section_heading("3.1", "Large-Scale Meteorological Dataset Versioning Principles")
    add_guidance_box(
        doc,
        "Explain the engineering rationale for decoupling large data from code repositories. "
        "Detail: (a) Characteristics of the Mekong Flash Drought dataset (15.6 MB Parquet containing 66,232 spatial-temporal rows across 34 stations); "
        "(b) Why tracking binaries directly in Git leads to severe repository bloat; and (c) How DVC creates cryptographic SHA-256 pointer files (.dvc)."
    )

    add_section_heading("3.2", "S3-Compatible Remote Storage Architecture on DagsHub")
    add_guidance_box(
        doc,
        "Document the remote storage integration with DagsHub. Detail: (a) The .dvc/config configuration linking to "
        "https://dagshub.com/YOUR_USERNAME/YOUR_REPO.dvc; (b) Authentication credentials setup (DAGSHUB_USER and DAGSHUB_TOKEN secrets); "
        "and (c) The mechanism by which team members and CI runners fetch data via 'dvc pull'."
    )

    add_section_heading("3.3", "Reproducible Pipeline Orchestration via DVC Pipeline DAG")
    add_guidance_box(
        doc,
        "Document the dvc.yaml pipeline configuration. Detail the four operational stages conforming to Studio 9: "
        "(1) 'preprocess' (aggregating pentad soil moisture); (2) 'monitor' (checking distribution drift); "
        "(3) 'train' (fitting LightGBM and calibrator); and (4) 'evaluate' (computing POD, CSI, Brier score). "
        "Show input dependencies (deps), output targets (outs), and parameter tracking."
    )

    add_section_heading("3.4", "Pipeline Execution, Data Synchronization, and Reproducibility Verification")
    add_guidance_box(
        doc,
        "Document the CLI verification procedures. Explain the output of: (a) 'dvc repro' (executing pipeline stages only when inputs change); "
        "(b) 'dvc push' (uploading artifacts to DagsHub remote); and (c) 'dvc status' (verifying pipeline up-to-date state)."
    )
    add_figure_placeholder(
        doc,
        "3.1",
        "DVC Pipeline Execution and Stage Tracking Terminal Output (dvc repro)",
        "Local terminal or CI runner log verifying command execution.",
        "Take a screenshot of the terminal showing 'dvc repro' running pipeline stages (preprocess -> monitor -> train -> evaluate)."
    )
    add_figure_placeholder(
        doc,
        "3.2",
        "DagsHub Remote Data Storage Dashboard and DVC Data Registry",
        "Must display 'https://dagshub.com/.../Mekong-flashdrought' in the browser address bar.",
        "Take a screenshot of the DagsHub web dashboard showing the versioned dataset (flash_drought_dataset.parquet), commit hash, and remote storage status."
    )

    # ==========================================
    # CHAPTER 4: GITHUB ACTIONS SETUP
    # ==========================================
    add_chapter_heading("4", "Continuous Integration and Continuous Delivery Workflow", "Final GitHub Actions Setup (12 Points)")
    add_guidance_box(
        doc,
        "CRITERION OBJECTIVE: Demonstrate a complete, production-grade GitHub Actions CI/CD workflow with all triggers. "
        "To achieve 'Excellent' (12/12 Pts), document: (1) Multi-trigger workflow configuration (.github/workflows/train.yml), "
        "(2) Execution order (DVC pull -> drift gatekeeper -> model retraining -> pytest), and (3) Artifact upload and logging."
    )

    add_section_heading("4.1", "GitHub Actions Workflow Architecture and Runner Configuration")
    add_guidance_box(
        doc,
        "Document the runner environment. Detail: (a) Base operating system (Ubuntu-latest); (b) Python 3.12 runtime provisioning; "
        "(c) Pip dependency caching strategy (actions/cache@v4) to accelerate CI execution; and (d) Environment variables."
    )

    add_section_heading("4.2", "Execution Lifecycle: Environment Provisioning, Drift Gating, and Training")
    add_guidance_box(
        doc,
        "Walk through the pipeline lifecycle step by step: "
        "Step 1: Checkout repository code; "
        "Step 2: Authenticate and pull versioned climate data from DagsHub via 'dvc pull'; "
        "Step 3: Execute automated data drift gatekeeper ('python monitor.py') checking PSI against critical thresholds; "
        "Step 4: Execute conditional model retraining and calibration ('python model.py'); "
        "Step 5: Run unit test regression suite ('pytest'); "
        "Step 6: Export and archive Studio 9 centralized artifacts."
    )

    add_section_heading("4.3", "Automated Verification, Execution Logs, and Artifact Storage")
    add_guidance_box(
        doc,
        "Document workflow outputs and verification artifacts. Detail: (a) Use of actions/upload-artifact@v4 to persist "
        "artifacts/ and reports/; (b) Job step execution times; and (c) Logging outputs confirming operational health."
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
    # CHAPTER 5: AGILE PROJECT MANAGEMENT (JIRA)
    # ==========================================
    add_chapter_heading("5", "Agile Project Management and Collaborative Workflow", "Use of Project Management Tool (8 Points)")
    add_guidance_box(
        doc,
        "CRITERION OBJECTIVE: Demonstrate that Agile backlogs are actively cleared, user stories are decomposed into technical tasks, "
        "and Jira is utilized effectively by all team members. "
        "To achieve 'Excellent' (8/8 Pts), document: (1) Scrum hierarchy, (2) User stories, (3) Story point estimations, and (4) Burndown analytics."
    )

    add_section_heading("5.1", "Jira Scrum Framework, Sprint Lifecycle, and Project Hierarchy")
    add_guidance_box(
        doc,
        "Describe the Agile setup. Detail: (a) Jira Software workspace (https://mekong-flashdrought.atlassian.net/jira/software/projects/SCRUM); "
        "(b) Sprint cadence (2-week sprints across development cycle); (c) The Definition of Done (DoD); "
        "and (d) Project epics (E1 Data, E2 Models, E3 Risk Map, E4 MLOps & DevOps, E5 Group Deliverables)."
    )

    add_section_heading("5.2", "User Story Decomposition and Work Breakdown Structure")
    add_guidance_box(
        doc,
        "Detail the user stories assigned to each team member. Fill out Table 5.1 with your Jira issue keys, "
        "story descriptions, assignees, story points, and final sprint status."
    )

    # Table 5.1 Jira Stories Skeleton
    tbl_jira = doc.add_table(rows=6, cols=5)
    j_headers = ["Issue Key", "User Story / Technical Task Summary", "Assignee", "Story Points", "Sprint Status"]
    for i, h in enumerate(j_headers):
        tbl_jira.cell(0, i).paragraphs[0].text = h
    
    jira_placeholders = [
        ["US1 · SCRUM-10", "As a provincial agriculture officer, I want reliable 7-day flash-drought probabilities to warn farmers", "Minh Doan Hoang Huynh", "8", "Done"],
        ["SCRUM-17/18", "Implement 4-stage flash drought percentile label rule and El Niño / dry-season sanity check", "Minh Doan Hoang Huynh", "5", "Done"],
        ["SCRUM-24/25", "Model regularization, isotonic probability calibration, and validation threshold optimization", "Minh Doan Hoang Huynh", "8", "Done"],
        ["US2 · SCRUM-13", "As a researcher, I want data, code, and models versioned, tested, and monitored for drift", "David Le", "8", "Done"],
        ["SCRUM-32/34", "Setup GitHub Actions multi-trigger CI/CD pipeline, DVC DagsHub remote, and automated retraining", "David Le", "8", "Done"]
    ]
    for r_idx, r_vals in enumerate(jira_placeholders, start=1):
        for c_idx, val in enumerate(r_vals):
            tbl_jira.cell(r_idx, c_idx).paragraphs[0].text = val
    
    style_table_headers_and_borders(tbl_jira, col_widths=[1.2, 2.5, 1.4, 0.7, 0.7])

    p_tbl5_cap = doc.add_paragraph()
    p_tbl5_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_tbl5_cap.paragraph_format.space_before = Pt(3)
    p_tbl5_cap.paragraph_format.space_after = Pt(10)
    r5c = p_tbl5_cap.add_run("Table 5.1: Work Breakdown Structure and User Story Decomposition on Jira Board")
    r5c.italic = True
    r5c.font.size = Pt(9.5)
    r5c.font.color.rgb = RGBColor(0x33, 0x41, 0x55)

    add_section_heading("5.3", "Sprint Execution, Cleared Backlog, and Burndown Velocity Analytics")
    add_guidance_box(
        doc,
        "Document sprint completion. Detail: (a) Workflow state transitions (Backlog -> To Do -> In Progress -> Code Review -> Done); "
        "(b) How task backlogs were systematically cleared; and (c) Sprint velocity and burndown trajectory."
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
    # CHAPTER 6: MODEL PERFORMANCE & DRIFT
    # ==========================================
    add_chapter_heading("6", "Model Performance Evaluation and System Drift Diagnostics", "Report Completeness & Professionalism (4 Points)")
    add_guidance_box(
        doc,
        "CRITERION OBJECTIVE: Provide rigorous academic depth, formal mathematics, and thorough technical analysis. "
        "To achieve 'Excellent' (4/4 Pts), document: (1) Studio 9 directory architecture, (2) LightGBM optimization "
        "and meteorological skill gains, and (3) Mathematical formulation of data drift metrics (PSI and KS-test)."
    )

    add_section_heading("6.1", "Centralized Artifact and Directory Architecture Standard")
    add_guidance_box(
        doc,
        "Document compliance with the Studio Activity 9 directory blueprint. "
        "Explain the purpose of each directory: artifacts/models/ (serialized booster + calibrator), "
        "artifacts/preprocessing/ (feature_columns.json), artifacts/metrics/ (evaluation and monitoring JSONs), "
        "artifacts/metadata/ (versioning tags and timestamps), reports/ (drift reports and summaries), "
        "and monitoring/logs/ (append-only audit trail)."
    )

    add_section_heading("6.2", "Model Regularization, Probability Calibration, and Skill Score Gains")
    add_guidance_box(
        doc,
        "Detail the algorithmic enhancements implemented in model.py: "
        "(a) Diagnosing the legacy baseline limitation (90.7% false negative rate due to arbitrary threshold th = 0.15 and tree overfitting on ONI); "
        "(b) Constraining tree depth (max_depth=3, num_leaves=7, colsample_bytree=0.5, subsample=0.8); "
        "(c) Validation-tuned decision threshold (tau* = 0.0424) maximizing the Critical Success Index (CSI / Threat Score); "
        "(d) Non-parametric probability calibration via Isotonic Regression; and "
        "(e) Asymmetric economic cost function (Loss = 15 * FN + 1 * FP) reflecting agricultural realities in Mekong rice cultivation. "
        "Fill out Table 6.1 with empirical benchmarks."
    )

    # Table 6.1 Benchmark Table Skeleton
    tbl_bench = doc.add_table(rows=10, cols=4)
    b_headers = ["Evaluation Metric", "Legacy Baseline Model", "Optimized Production Model", "Operational Impact & Skill Gain"]
    for i, h in enumerate(b_headers):
        tbl_bench.cell(0, i).paragraphs[0].text = h
    
    bench_data = [
        ["ROC-AUC Score", "0.8815", "0.9039 (Val: 0.9145)", "Exceeds 0.90 excellent discrimination threshold"],
        ["PR-AUC (Average Precision)", "0.0694", "0.0664", "Nearly 10x higher than empirical base rate (0.68%)"],
        ["Probability of Detection (POD / Recall)", "0.0932 (11/118 onsets)", "0.3051 (36/118 onsets)", "3.3x increase in detected flash drought events"],
        ["Advisory Tier Detection Rate (th >= 0.010)", "Not Supported", "55.1% (65/118 onsets)", "Captures > 50% of events at 7-day lead time"],
        ["Critical Success Index (CSI / Threat Score)", "0.0468", "0.0716", "+53.0% operational threat skill gain"],
        ["Harmonic F1-Score", "0.0894", "0.1336", "+49.4% harmonic mean balance improvement"],
        ["Calibrated Brier Score Loss", "0.00840", "0.00673", "Outperforms Climatology Reference (0.00676)"],
        ["Brier Skill Score (BSS vs Climatology)", "Negative Skill", "+0.0044", "Positive probabilistic forecast skill"],
        ["Training Pipeline Latency", "~1.50s", "1.85s", "Ultra-fast runner execution on GitHub Actions"]
    ]
    for r_idx, r_vals in enumerate(bench_data, start=1):
        for c_idx, val in enumerate(r_vals):
            tbl_bench.cell(r_idx, c_idx).paragraphs[0].text = val
    
    style_table_headers_and_borders(tbl_bench, col_widths=[2.1, 1.4, 1.5, 1.5])

    p_tbl6_cap = doc.add_paragraph()
    p_tbl6_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_tbl6_cap.paragraph_format.space_before = Pt(3)
    p_tbl6_cap.paragraph_format.space_after = Pt(10)
    r6c = p_tbl6_cap.add_run("Table 6.1: Empirical Performance Benchmark Comparison on Test Set (2019–2025)")
    r6c.italic = True
    r6c.font.size = Pt(9.5)
    r6c.font.color.rgb = RGBColor(0x33, 0x41, 0x55)

    add_figure_placeholder(
        doc,
        "6.1",
        "Diagnostic Model Evaluation Quad-Panel (model_results.png)",
        "Generated directly by model.py and saved in repository root.",
        "Insert the generated 'model_results.png' figure showing ROC/PR curves, reliability diagram, threshold sweep, and cumulative gains."
    )

    add_section_heading("6.3", "Statistical Data Drift Monitoring Formulation and Validation")
    add_guidance_box(
        doc,
        "Document the mathematical formulation of data drift in monitor.py: "
        "(a) Population Stability Index (PSI): PSI = sum((Actual_i - Expected_i) * ln(Actual_i / Expected_i)) across 10 decile bins; "
        "(b) Two-sample Kolmogorov-Smirnov test (D = sup |F1(x) - F2(x)|) detecting cumulative divergence at alpha = 0.01; "
        "(c) Three-tier operational alert policy: PSI < 0.10 (No Drift), 0.10 <= PSI < 0.25 (Moderate Drift), PSI >= 0.25 (Significant Drift -> Retrain Required); "
        "and (d) Validation on prospective 2026 climate stream detecting surface temperature drift (t2m_c PSI = 0.5073) and setting retrain_required = True."
    )
    add_figure_placeholder(
        doc,
        "6.2",
        "Population Stability Index (PSI) Feature Drift Summary Chart (reports/drift_summary.png)",
        "Generated directly by monitor.py and saved in reports/ directory.",
        "Insert the generated 'reports/drift_summary.png' horizontal bar chart displaying top feature PSIs with Warning (0.10) and Critical (0.25) threshold markers."
    )

    # ==========================================
    # CHAPTER 7: CONTRIBUTION
    # ==========================================
    add_chapter_heading("7", "Workload Distribution and Individual Contribution Statements", "Contribution (6 Points)")
    add_guidance_box(
        doc,
        "CRITERION OBJECTIVE: Demonstrate sufficient and balanced share of work across all individual team members. "
        "To achieve 'Excellent' (6/6 Pts), provide: (1) A balanced workload matrix (33.3% each), "
        "(2) Individual contribution statements authored by each student, and (3) Team consensus sign-off."
    )

    add_section_heading("7.1", "Workload Equity Breakdown Matrix")
    add_guidance_box(
        doc,
        "Verify that workload is evenly distributed across engineering disciplines. "
        "Fill out Table 7.1 showing balanced percentage contributions."
    )

    # Table 7.1 Contribution Table Skeleton
    tbl_contrib = doc.add_table(rows=4, cols=5)
    ct_headers = ["Team Member", "Student ID", "Engineering Role & Focus Area", "Key Deliverables & Pull Requests", "Workload %"]
    for i, h in enumerate(ct_headers):
        tbl_contrib.cell(0, i).paragraphs[0].text = h
    
    contrib_placeholders = [
        ["Thanh Hung Pham", "104773186", "Project Manager / Scrum Master", "Jira backlog grooming, sprint ceremonies, system blueprint, report coordination", "33.3%"],
        ["Minh Doan Hoang Huynh", "104777308", "AI/ML Engineer", "model.py optimization, monitor.py drift detection, calibration, PR #2 author", "33.3%"],
        ["Tien Dung Le (David)", "104977412", "DevOps / MLOps Engineer", "GitHub Actions workflows (train.yml), DVC DagsHub remote, PR #1 author & review", "33.3%"]
    ]
    for r_idx, r_vals in enumerate(contrib_placeholders, start=1):
        for c_idx, val in enumerate(r_vals):
            tbl_contrib.cell(r_idx, c_idx).paragraphs[0].text = val
    
    style_table_headers_and_borders(tbl_contrib, col_widths=[1.5, 1.1, 1.8, 1.5, 0.6])

    p_tbl7_cap = doc.add_paragraph()
    p_tbl7_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_tbl7_cap.paragraph_format.space_before = Pt(3)
    p_tbl7_cap.paragraph_format.space_after = Pt(10)
    r7c = p_tbl7_cap.add_run("Table 7.1: Group 5 Workload Equity and Technical Deliverables Distribution Matrix")
    r7c.italic = True
    r7c.font.size = Pt(9.5)
    r7c.font.color.rgb = RGBColor(0x33, 0x41, 0x55)

    add_section_heading("7.2", "Individual Narrative Statements of Engineering Contributions")
    
    # Placeholders for individual statements
    def add_member_statement_placeholder(name, role, prompt_text):
        p_name = doc.add_paragraph()
        p_name.paragraph_format.space_before = Pt(8)
        p_name.paragraph_format.space_after = Pt(2)
        r_n = p_name.add_run(f"Individual Statement: {name} ({role})")
        r_n.bold = True
        r_n.font.size = Pt(11)
        r_n.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)
        
        add_guidance_box(doc, prompt_text)
        
        p_entry = doc.add_paragraph()
        p_entry.paragraph_format.space_before = Pt(2)
        p_entry.paragraph_format.space_after = Pt(8)
        r_ent = p_entry.add_run("[ Write personal narrative statement here (approx. 100–150 words) detailing specific contributions, authored files, and peer reviews. ]")
        r_ent.italic = True
        r_ent.font.size = Pt(10)
        r_ent.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)

    add_member_statement_placeholder(
        "Thanh Hung Pham",
        "Management – Project Manager / Scrum Master",
        "Detail your leadership of sprint planning and daily standups, Jira backlog maintenance, tracking story points, "
        "overseeing system architecture consistency, coordinating documentation integration, and verifying report completeness."
    )
    add_member_statement_placeholder(
        "Minh Doan Hoang Huynh",
        "AI/ML Engineer",
        "Detail your technical ownership of model.py and monitor.py: implementing tree regularization, validation threshold tuning (tau* = 0.0424), "
        "isotonic probability calibration, population stability index (PSI) drift monitoring, Studio 9 centralized artifact structuring, "
        "and authoring Pull Request #2 with full academic documentation."
    )
    add_member_statement_placeholder(
        "Tien Dung Le (David)",
        "DevOps / MLOps Engineer",
        "Detail your implementation of GitHub Actions automated CI/CD workflows (.github/workflows/train.yml), multi-trigger configuration "
        "(data push, cron schedule, workflow_dispatch), DVC remote storage setup on DagsHub, CI runner caching, and reviewing Pull Request #2."
    )

    add_section_heading("7.3", "Team Collaboration Agreement and Consensus Sign-Off")
    add_guidance_box(
        doc,
        "Insert the formal team consensus statement confirming that all team members contributed equally, "
        "upheld academic integrity, reviewed each other's deliverables, and agreed on the balanced workload distribution."
    )
    
    # Sign-off box
    tbl_sign = doc.add_table(rows=4, cols=4)
    s_headers = ["Member Name", "Assigned Role", "Workload Confirmation", "Signature / Date"]
    for i, h in enumerate(s_headers):
        tbl_sign.cell(0, i).paragraphs[0].text = h
    
    sign_data = [
        ["Thanh Hung Pham", "Project Manager / Scrum Master", "Confirmed (33.3%)", "[ Signed / Date ]"],
        ["Minh Doan Hoang Huynh", "AI/ML Engineer", "Confirmed (33.3%)", "[ Signed / Date ]"],
        ["Tien Dung Le (David)", "DevOps / MLOps Engineer", "Confirmed (33.3%)", "[ Signed / Date ]"]
    ]
    for r_idx, r_vals in enumerate(sign_data, start=1):
        for c_idx, val in enumerate(r_vals):
            tbl_sign.cell(r_idx, c_idx).paragraphs[0].text = val
    
    style_table_headers_and_borders(tbl_sign, col_widths=[1.8, 2.0, 1.4, 1.3])

    # ==========================================
    # APPENDIX: PRESENTATION DEMO & QA AUDIT
    # ==========================================
    doc.add_page_break()
    p_app = doc.add_paragraph()
    p_app.paragraph_format.space_before = Pt(18)
    p_app.paragraph_format.space_after = Pt(4)
    r_ap = p_app.add_run("Appendix: Presentation Live Demo Protocol and Quality Assurance Audit")
    r_ap.bold = True
    r_ap.font.name = "Calibri"
    r_ap.font.size = Pt(16)
    r_ap.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)

    add_guidance_box(
        doc,
        "The Canvas prompt states: 'The fully automated pipeline should be created so you can do a live demo of it in the presentation.' "
        "Use this Appendix to document: (1) The step-by-step live demo procedure to perform during your final presentation; "
        "and (2) Quality assurance evidence confirming that all automated unit tests (pytest) and static linters (ruff) pass with zero errors."
    )

    p_demo_proto = doc.add_paragraph()
    p_demo_proto.paragraph_format.space_before = Pt(8)
    r_dp_title = p_demo_proto.add_run("Live Presentation Demonstration Runbook (Step-by-Step Procedure):\n")
    r_dp_title.bold = True
    r_dp_title.font.size = Pt(11)
    r_dp_title.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)

    demo_steps = [
        ("Step 1: Live Trigger", "Push a simulated new data batch to the repository (e.g. updating 'data/new_data.csv') or trigger via GitHub Actions 'Run workflow' button live on screen."),
        ("Step 2: Runner Observation", "Open the GitHub Actions interface live, showing the workflow automatically start and execute the steps: environment setup, DVC pull, drift check, and model retraining."),
        ("Step 3: Drift Detection Logging", "Highlight runner log output showing 'python monitor.py' computing feature PSIs and confirming whether retraining is mandated."),
        ("Step 4: Artifact Archival", "Navigate to the summary page and demonstrate that updated models, metrics JSONs, and diagnostic plots are automatically uploaded to GitHub Artifacts.")
    ]
    for s_title, s_desc in demo_steps:
        p_step = doc.add_paragraph()
        p_step.paragraph_format.space_before = Pt(2)
        p_step.paragraph_format.space_after = Pt(4)
        r_st = p_step.add_run(f"• {s_title}: ")
        r_st.bold = True
        r_st.font.size = Pt(10)
        r_st.font.color.rgb = RGBColor(0x33, 0x41, 0x55)
        r_sd = p_step.add_run(s_desc)
        r_sd.font.size = Pt(10)
        r_sd.font.color.rgb = RGBColor(0x47, 0x55, 0x69)

    p_qa = doc.add_paragraph()
    p_qa.paragraph_format.space_before = Pt(10)
    p_qa.paragraph_format.space_after = Pt(4)
    r_qa_title = p_qa.add_run("Automated Regression Test Suite and Code Quality Compliance Audit:")
    r_qa_title.bold = True
    r_qa_title.font.size = Pt(11)
    r_qa_title.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)

    # QA Table
    tbl_qa = doc.add_table(rows=4, cols=4)
    qa_headers = ["Quality Assurance Dimension", "Verification Tool", "Scope & Target Files", "Execution Outcome"]
    for i, h in enumerate(qa_headers):
        tbl_qa.cell(0, i).paragraphs[0].text = h
    
    qa_data = [
        ["MLOps Unit & Regression Testing", "pytest v8.3.5", "tests/ (data quality, leakage, labels, drift)", "9 Passed in 3.45s (100% Passing)"],
        ["Static Code Analysis & Linting", "Ruff linter v0.8", "model.py, monitor.py, src/", "0 Errors / 0 Warnings (PEP 8 Compliant)"],
        ["Pipeline Execution Latency", "Python time profiler", "Full training + drift monitoring execution", "2.30 seconds total runner execution time"]
    ]
    for r_idx, r_vals in enumerate(qa_data, start=1):
        for c_idx, val in enumerate(r_vals):
            tbl_qa.cell(r_idx, c_idx).paragraphs[0].text = val
    
    style_table_headers_and_borders(tbl_qa, col_widths=[1.8, 1.4, 2.0, 1.3])

    # Save Document
    output_path = r"F:\Downloads\ai_ml\docs\reports\TASK3_FINAL_REPORT_TEMPLATE.docx"
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    doc.save(output_path)
    print(f"SUCCESS: Report template generated at: {output_path}")

if __name__ == "__main__":
    build_pure_template()
