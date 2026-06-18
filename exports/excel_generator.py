import openpyxl
import re
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# Design Palette: Navy and Ice Blue
HEADER_FILL = PatternFill(start_color="1F497D", end_color="1F497D", fill_type="solid")
HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
ZEBRA_FILL = PatternFill(start_color="F2F5F8", end_color="F2F5F8", fill_type="solid")
WHITE_FILL = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")

TITLE_FONT = Font(name="Calibri", size=16, bold=True, color="1F497D")
SUBTITLE_FONT = Font(name="Calibri", size=11, italic=True, color="595959")
SECTION_FONT = Font(name="Calibri", size=12, bold=True, color="1F497D")
BOLD_FONT = Font(name="Calibri", size=11, bold=True)
REGULAR_FONT = Font(name="Calibri", size=11)

THIN_BORDER = Border(
    left=Side(style='thin', color='D9D9D9'),
    right=Side(style='thin', color='D9D9D9'),
    top=Side(style='thin', color='D9D9D9'),
    bottom=Side(style='thin', color='D9D9D9')
)

DOUBLE_BOTTOM_BORDER = Border(
    left=Side(style='thin', color='D9D9D9'),
    right=Side(style='thin', color='D9D9D9'),
    top=Side(style='thin', color='D9D9D9'),
    bottom=Side(style='double', color='1F497D')
)

def build_evaluation_excel(candidates_list, output_path):
    """
    Generates a professionally styled Excel workbook containing:
    1. Master Ranking Sheet
    2. Individual evaluation scorecards for each candidate on separate tabs.
    """
    wb = openpyxl.Workbook()
    
    # 1. Create Master Ranking Sheet
    ws_master = wb.active
    ws_master.title = "Master Ranking"
    
    # Enable Gridlines
    ws_master.views.sheetView[0].showGridLines = True
    
    # Add Title
    ws_master["A1"] = "Faculty Recruitment Evaluation Dashboard"
    ws_master["A1"].font = TITLE_FONT
    ws_master["A2"] = "Master Candidate Ranking Sheet (Generated Offline)"
    ws_master["A2"].font = SUBTITLE_FONT
    
    # Table Headers
    headers = [
        "Rank", "Candidate Name", "Graduate", "Post Graduate", "PhD", 
        "Teaching Experience", "Research Guidance", "Publications", "Patents", 
        "Extra Curricular", "Total Score"
    ]
    
    header_row = 4
    for col_idx, header in enumerate(headers, 1):
        cell = ws_master.cell(row=header_row, column=col_idx, value=header)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN_BORDER
        
    # Populate Data
    for row_idx, candidate in enumerate(candidates_list, 1):
        r_num = header_row + row_idx
        
        # Zebra striping
        row_fill = ZEBRA_FILL if row_idx % 2 == 0 else WHITE_FILL
        
        # Extract metadata
        from database.db_manager import get_candidate_details
        cand_detail = get_candidate_details(candidate["id"])
        ext_info = cand_detail.get("extracted_info", {}) if cand_detail else {}
        
        # Check degree indicators
        highest_q = candidate.get("highest_qualification", "None")
        grad_status = "Yes" if highest_q in ["Graduate", "Post Graduate", "PhD"] else "No"
        pg_status = "Yes" if highest_q in ["Post Graduate", "PhD"] else "No"
        phd_status = "Yes" if highest_q == "PhD" else "No"
        
        # Compile row values
        row_values = [
            candidate.get("rank", row_idx),
            candidate.get("name", "Unknown"),
            grad_status,
            pg_status,
            phd_status,
            f"{candidate.get('teaching_experience_years', 0.0)} yrs",
            f"{ext_info.get('research_guidance', {}).get('phd_scholars_guided', 0)} PhD / {ext_info.get('research_guidance', {}).get('pg_students_guided', 0)} PG",
            f"{ext_info.get('publications', {}).get('total_publications', 0)} papers",
            f"{ext_info.get('patents', {}).get('granted_patents', 0)} G / {ext_info.get('patents', {}).get('filed_patents', 0)} F",
            ", ".join(ext_info.get("extra_curricular_activities", [])) if ext_info.get("extra_curricular_activities") else "None",
            candidate.get("total_score", 0.0)
        ]
        
        for col_idx, val in enumerate(row_values, 1):
            cell = ws_master.cell(row=r_num, column=col_idx, value=val)
            cell.font = REGULAR_FONT
            cell.border = THIN_BORDER
            cell.fill = row_fill
            
            # Alignments
            if col_idx in [1, 3, 4, 5]:
                cell.alignment = Alignment(horizontal="center")
            elif col_idx in [6, 7, 8, 9, 11]:
                cell.alignment = Alignment(horizontal="right")
            else:
                cell.alignment = Alignment(horizontal="left")
                
            # Bold for Total Score and Name
            if col_idx in [2, 11]:
                cell.font = BOLD_FONT

    # Adjust Master Column Widths
    for col in ws_master.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            if cell.row < 3: # Skip titles
                continue
            if cell.value:
                max_len = max(max_len, len(str(cell.value)))
        ws_master.column_dimensions[col_letter].width = max(max_len + 4, 12)
        
    # Set Row height for headers
    ws_master.row_dimensions[header_row].height = 25
    
    # 2. Add individual tabs for each candidate
    for cand in candidates_list:
        # Load complete profile
        from database.db_manager import get_candidate_details
        details = get_candidate_details(cand["id"])
        if not details:
            continue
            
        ext_info = details.get("extracted_info", {})
        
        # Sheet title must be <= 31 chars and cannot contain special chars
        sheet_title = re.sub(r"[\\*?:/\[\]]", "", details["name"])[:28]
        ws_cand = wb.create_sheet(title=sheet_title)
        
        # Enable gridlines
        ws_cand.views.sheetView[0].showGridLines = True
        
        # Title block
        ws_cand["A1"] = f"Candidate Evaluation Scorecard"
        ws_cand["A1"].font = TITLE_FONT
        ws_cand["A2"] = f"Candidate Name: {details['name']}"
        ws_cand["A2"].font = BOLD_FONT
        
        # Meta info
        ws_cand["A4"] = "Email:"
        ws_cand["A4"].font = BOLD_FONT
        ws_cand["B4"] = details.get("email", "Not provided")
        ws_cand["B4"].font = REGULAR_FONT
        
        ws_cand["A5"] = "Phone:"
        ws_cand["A5"].font = BOLD_FONT
        ws_cand["B5"] = details.get("phone", "Not provided")
        ws_cand["B5"].font = REGULAR_FONT
        
        ws_cand["A6"] = "Highest Qual:"
        ws_cand["A6"].font = BOLD_FONT
        ws_cand["B6"] = details.get("highest_qualification", "None")
        ws_cand["B6"].font = REGULAR_FONT
        
        ws_cand["A7"] = "Teaching Experience:"
        ws_cand["A7"].font = BOLD_FONT
        ws_cand["B7"] = f"{details.get('teaching_experience_years', 0.0)} years"
        ws_cand["B7"].font = REGULAR_FONT
        
        # Score Summary Table Headers
        ws_cand["A9"] = "Evaluation Metric"
        ws_cand["A9"].font = HEADER_FONT
        ws_cand["A9"].fill = HEADER_FILL
        ws_cand["A9"].alignment = Alignment(horizontal="left")
        ws_cand["A9"].border = THIN_BORDER
        
        ws_cand["B9"] = "Calculated Score"
        ws_cand["B9"].font = HEADER_FONT
        ws_cand["B9"].fill = HEADER_FILL
        ws_cand["B9"].alignment = Alignment(horizontal="right")
        ws_cand["B9"].border = THIN_BORDER
        
        # Score rows
        scores_map = [
            ("Academic Qualification Score", details.get("qualification_score", 0.0)),
            ("Research Publications Score", details.get("publication_score", 0.0)),
            ("Teaching Experience Score", details.get("teaching_score", 0.0)),
            ("Research Guidance Score", details.get("research_guidance_score", 0.0)),
            ("Patents Score", details.get("patent_score", 0.0)),
            ("Extra-Curricular Score", details.get("extracurricular_score", 0.0)),
        ]
        
        for idx, (metric, score) in enumerate(scores_map, 10):
            ws_cand.cell(row=idx, column=1, value=metric).font = REGULAR_FONT
            ws_cand.cell(row=idx, column=1).border = THIN_BORDER
            
            c_score = ws_cand.cell(row=idx, column=2, value=score)
            c_score.font = REGULAR_FONT
            c_score.border = THIN_BORDER
            c_score.alignment = Alignment(horizontal="right")
            
        # Total Row
        total_row_idx = len(scores_map) + 10
        ws_cand.cell(row=total_row_idx, column=1, value="TOTAL SCORE").font = BOLD_FONT
        ws_cand.cell(row=total_row_idx, column=1).border = DOUBLE_BOTTOM_BORDER
        
        total_cell = ws_cand.cell(row=total_row_idx, column=2, value=details.get("total_score", 0.0))
        total_cell.font = BOLD_FONT
        total_cell.border = DOUBLE_BOTTOM_BORDER
        total_cell.alignment = Alignment(horizontal="right")
        
        # Section: Explainable AI Report
        report_start_row = total_row_idx + 3
        ws_cand.cell(row=report_start_row, column=1, value="Explainable AI Evaluation Report").font = SECTION_FONT
        
        # Print explanation report line-by-line
        report_text = details.get("explanation_report", "")
        report_lines = report_text.split("\n")
        
        for l_offset, line in enumerate(report_lines):
            r = report_start_row + 1 + l_offset
            # To look nice, we write line to cell A
            ws_cand.cell(row=r, column=1, value=line).font = Font(name="Courier New", size=10)
            # Merge cell A and B for long text lines
            ws_cand.merge_cells(start_row=r, start_column=1, end_row=r, end_column=4)
            
        # Set column widths
        ws_cand.column_dimensions["A"].width = 32
        ws_cand.column_dimensions["B"].width = 20
        ws_cand.column_dimensions["C"].width = 15
        ws_cand.column_dimensions["D"].width = 15
        
    # Save Workbook
    wb.save(output_path)
    wb.close()
    return True
