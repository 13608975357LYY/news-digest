"""Excel output plugin - generates formatted .xlsx reports."""

import os
import logging
from typing import Dict, List

import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from news_digest.outputs.base import BaseOutput
from news_digest.utils.time_utils import today_str, now_cst

logger = logging.getLogger(__name__)

# Platform color palette
PLATFORM_COLORS = {
    "GitHub":      "E8F5E9",
    "Hacker News": "FFF3E0",
    "Reddit":      "E3F2FD",
    "arXiv":       "F3E5F5",
    "YouTube":     "FFEBEE",
    "Google News": "E1F5FE",
    "36氪":         "FFF9C4",
    "量子位":        "FCE4EC",
    "机器之心":      "E0F2F1",
    "Papers With Code": "EDE7F6",
}


class ExcelOutput(BaseOutput):
    output_id = "excel"
    name = "Excel Report"

    def emit(self, report) -> bool:
        output_dir = self.config.get("output_dir", "./output")
        filename_tpl = self.config.get("filename_template", "NewsDigest_{date}.xlsx")
        filename = filename_tpl.replace("{date}", report.date or today_str())
        os.makedirs(output_dir, exist_ok=True)

        output_path = os.path.join(output_dir, filename)
        try:
            self._generate(report, output_path)
        except PermissionError:
            ts = now_cst().strftime("%H%M")
            alt_name = filename.replace(".xlsx", f"_{ts}.xlsx")
            output_path = os.path.join(output_dir, alt_name)
            self._generate(report, output_path)

        report.output_path = output_path
        logger.info(f"Excel saved: {output_path}")
        return True

    def _generate(self, report, output_path: str):
        news_sorted = sorted(report.items, key=lambda x: (x["platform"], -x["popularity"]))

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "News Digest"

        # Styles
        header_font = Font(name="Arial", size=11, bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="1A1A2E", end_color="1A1A2E", fill_type="solid")
        header_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell_font = Font(name="Arial", size=10)
        link_font = Font(name="Arial", size=10, color="0563C1", underline="single")
        cell_align = Alignment(vertical="center", wrap_text=True)
        center_align = Alignment(horizontal="center", vertical="center")
        thin_border = Border(
            left=Side(style="thin", color="D0D0D0"),
            right=Side(style="thin", color="D0D0D0"),
            top=Side(style="thin", color="D0D0D0"),
            bottom=Side(style="thin", color="D0D0D0"),
        )

        # Title
        ws.merge_cells("A1:G1")
        title_cell = ws["A1"]
        title_cell.value = f"📰 {report.topic_title} — {report.date or today_str()}"
        title_cell.font = Font(name="Arial", size=16, bold=True, color="1A1A2E")
        title_cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[1].height = 40

        # Stats
        ws.merge_cells("A2:G2")
        ws["A2"].value = f"Total: {report.total_items} items | {len(report.platform_stats)} platforms"
        ws["A2"].font = Font(name="Arial", size=9, color="888888")
        ws["A2"].alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[2].height = 24

        # Headers
        headers = ["#", "Platform", "Title", "Link", "Keywords", "Time", "Popularity"]
        widths = [6, 22, 55, 45, 40, 18, 10]
        for col_idx, (h, w) in enumerate(zip(headers, widths), 1):
            cell = ws.cell(row=3, column=col_idx, value=h)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_align
            cell.border = thin_border
            ws.column_dimensions[get_column_letter(col_idx)].width = w
        ws.row_dimensions[3].height = 28

        # Data rows
        for i, news in enumerate(news_sorted):
            row = i + 4
            platform = news.get("platform", "")

            # Find color
            fill_color = None
            for key, color in PLATFORM_COLORS.items():
                if key in platform:
                    fill_color = PatternFill(start_color=color, end_color=color, fill_type="solid")
                    break

            ws.cell(row=row, column=1, value=i + 1).font = cell_font
            ws.cell(row=row, column=1).alignment = center_align
            ws.cell(row=row, column=1).border = thin_border

            platform_cell = ws.cell(row=row, column=2, value=platform)
            platform_cell.font = Font(name="Arial", size=10, bold=True)
            platform_cell.alignment = center_align
            platform_cell.border = thin_border
            if fill_color:
                platform_cell.fill = fill_color

            title_cell = ws.cell(row=row, column=3, value=news.get("title", ""))
            title_cell.font = Font(name="Arial", size=10, bold=True)
            title_cell.alignment = cell_align
            title_cell.border = thin_border

            url = news.get("url", "")
            link_cell = ws.cell(row=row, column=4, value=url)
            link_cell.font = link_font
            link_cell.alignment = cell_align
            link_cell.border = thin_border
            if url:
                try:
                    link_cell.hyperlink = url
                except Exception:
                    pass

            ws.cell(row=row, column=5, value=news.get("keywords", "")).font = Font(name="Arial", size=9)
            ws.cell(row=row, column=5).alignment = cell_align
            ws.cell(row=row, column=5).border = thin_border

            ws.cell(row=row, column=6, value=news.get("published_at", "")).font = cell_font
            ws.cell(row=row, column=6).alignment = center_align
            ws.cell(row=row, column=6).border = thin_border

            pop = news.get("popularity", 0)
            pop_cell = ws.cell(row=row, column=7, value=pop if pop else "")
            pop_cell.font = cell_font
            pop_cell.alignment = center_align
            pop_cell.border = thin_border
            if pop and pop > 500:
                pop_cell.font = Font(name="Arial", size=10, bold=True, color="FF5722")

            ws.row_dimensions[row].height = 22

        # Footer
        footer_row = len(news_sorted) + 5
        ws.merge_cells(f"A{footer_row}:G{footer_row}")
        ws.cell(row=footer_row, column=1).value = (
            f"Generated: {now_cst().strftime('%Y-%m-%d %H:%M')} | "
            "News Digest - https://github.com/yourusername/news-digest"
        )
        ws.cell(row=footer_row, column=1).font = Font(name="Arial", size=8, color="AAAAAA")

        ws.freeze_panes = "A4"
        ws.auto_filter.ref = f"A3:G{len(news_sorted) + 3}"
        wb.save(output_path)
