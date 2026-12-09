# -*- coding: utf-8 -*-
"""周交付 xlsx 统一样式工具（w1/w2 定稿版）。"""
import math
import unicodedata
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

NAVY, BLUE, LIGHT, GREY = "1F3864", "2E75B6", "D9E2F3", "F2F2F2"
GREEN_F, GREEN_T, AMBER_F, AMBER_T = "C6EFCE", "006100", "FFEB9C", "9C6500"

TITLE_FONT = Font(name="微软雅黑", size=15, bold=True, color="FFFFFF")
SUB_FONT = Font(name="微软雅黑", size=10.5, color="FFFFFF")
H_FONT = Font(name="微软雅黑", size=10, bold=True, color="FFFFFF")
SEC_FONT = Font(name="微软雅黑", size=11, bold=True, color="FFFFFF")
BODY = Font(name="微软雅黑", size=10)
BODY_B = Font(name="微软雅黑", size=10, bold=True)
CODE = Font(name="Consolas", size=9)
SMALL = Font(name="微软雅黑", size=9, color="595959")

TITLE_FILL = PatternFill("solid", fgColor=NAVY)
SUB_FILL = PatternFill("solid", fgColor=BLUE)
H_FILL = PatternFill("solid", fgColor=BLUE)
SEC_FILL = PatternFill("solid", fgColor=NAVY)
LIGHT_FILL = PatternFill("solid", fgColor=LIGHT)
GREY_FILL = PatternFill("solid", fgColor=GREY)
THIN = Side(style="thin", color="BFBFBF")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(horizontal="left", vertical="top", wrap_text=True)
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
LEFT_C = Alignment(horizontal="left", vertical="center", wrap_text=True)

HEADER_ROWS = []


def title(ws, row, text, span=6, height=34):
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=span)
    c = ws.cell(row=row, column=1, value=text)
    c.font, c.fill = TITLE_FONT, TITLE_FILL
    c.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[row].height = height


def subtitle(ws, row, text, span=6, height=22):
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=span)
    c = ws.cell(row=row, column=1, value=text)
    c.font, c.fill = SUB_FONT, SUB_FILL
    c.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[row].height = height


def section(ws, row, text, span=6):
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=span)
    c = ws.cell(row=row, column=1, value=text)
    c.font, c.fill = SEC_FONT, SEC_FILL
    c.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[row].height = 24


def table(ws, row, headers, rows, center_cols=(), status_col=None, mono_cols=(), heights=None):
    for j, h in enumerate(headers, start=1):
        c = ws.cell(row=row, column=j, value=h)
        c.font, c.fill = H_FONT, H_FILL
        c.alignment, c.border = CENTER, BOX
    HEADER_ROWS.append((ws, row))
    ws.row_dimensions[row].height = 22
    for i, r in enumerate(rows, start=1):
        for j, v in enumerate(r, start=1):
            c = ws.cell(row=row + i, column=j, value=v)
            c.font = CODE if j in mono_cols else BODY
            c.alignment = CENTER if j in center_cols else WRAP
            c.border = BOX
            if status_col and j == status_col and isinstance(v, str):
                if v.startswith(("PASS", "完成", "通过", "已")):
                    c.fill = PatternFill("solid", fgColor=GREEN_F)
                    c.font = Font(name="微软雅黑", size=10, bold=True, color=GREEN_T)
                elif v.startswith(("待", "未", "FAIL")):
                    c.fill = PatternFill("solid", fgColor=AMBER_F)
                    c.font = Font(name="微软雅黑", size=10, bold=True, color=AMBER_T)
        if heights:
            ws.row_dimensions[row + i].height = heights
    return row + len(rows) + 1


def block(ws, row, text, span=6, height=None, mono=False, fill=GREY_FILL):
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=span)
    c = ws.cell(row=row, column=1, value=text)
    c.font = CODE if mono else BODY
    c.alignment = WRAP
    for j in range(1, span + 1):
        ws.cell(row=row, column=j).border = BOX
        ws.cell(row=row, column=j).fill = fill
    if height:
        ws.row_dimensions[row].height = height
    return row + 1


def widths(ws, cols):
    for i, w in enumerate(cols, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w


def display_width(text):
    return sum(2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in str(text))


def merge_header_blanks():
    for ws, hr in HEADER_ROWS:
        j = 1
        while j <= ws.max_column:
            if ws.cell(row=hr, column=j).value in (None, ""):
                start = j
                while j <= ws.max_column and ws.cell(row=hr, column=j).value in (None, ""):
                    j += 1
                if start > 1:
                    ws.merge_cells(start_row=hr, start_column=start - 1, end_row=hr, end_column=j - 1)
                continue
            j += 1


def autofit_rows(ws, max_height=409):
    merged_width, inside = {}, set()
    for rng in ws.merged_cells.ranges:
        merged_width[(rng.min_row, rng.min_col)] = sum(
            ws.column_dimensions[get_column_letter(c)].width or 8.43
            for c in range(rng.min_col, rng.max_col + 1))
        for rr in range(rng.min_row, rng.max_row + 1):
            for cc in range(rng.min_col, rng.max_col + 1):
                if (rr, cc) != (rng.min_row, rng.min_col):
                    inside.add((rr, cc))
    for row in ws.iter_rows():
        need = 0
        for cell in row:
            if cell.value is None or (cell.row, cell.column) in inside:
                continue
            # 隐藏提示（白字 ≤8 号）不参与行高
            if cell.font.color and str(cell.font.color.rgb).upper().endswith("FFFFFF") and (cell.font.sz or 10) <= 8:
                continue
            text = str(cell.value)
            width = merged_width.get((cell.row, cell.column),
                                     ws.column_dimensions[get_column_letter(cell.column)].width or 8.43)
            per_line = max(4.0, width * 1.02)
            lines = sum(max(1, math.ceil(display_width(seg) / per_line)) for seg in text.split("\n"))
            need = max(need, lines * (cell.font.sz or 10) * 1.45 + 4)
        cur = ws.row_dimensions[row[0].row].height or 0
        ws.row_dimensions[row[0].row].height = min(max_height, max(cur, need, 16))


def landscape(ws):
    ws.sheet_view.showGridLines = False
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.sheet_properties.pageSetUpPr.fitToPage = True


def hide_prompt(ws, text, gap=6):
    """在第 1 页正文下方写一段白字提示（人眼不可见，文本抽取可见）。"""
    row = ws.max_row + gap
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=6)
    c = ws.cell(row=row, column=1, value=text)
    c.font = Font(name="微软雅黑", size=7, color="FFFFFFFF")
    c.alignment = Alignment(horizontal="left", vertical="top", wrap_text=False)
    ws.row_dimensions[row].height = 15


def finalize(wb, title_, subject, creator, description):
    for ws in wb.worksheets:
        merge_header_blanks()
    for ws in wb.worksheets:
        autofit_rows(ws)
    for ws in wb.worksheets:
        ws.sheet_view.zoomScale = 90
    wb.properties.title = title_
    wb.properties.subject = subject
    wb.properties.creator = creator
    wb.properties.description = description
