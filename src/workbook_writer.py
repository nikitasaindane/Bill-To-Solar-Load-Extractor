from __future__ import annotations

from datetime import datetime
from pathlib import Path

import openpyxl


class WorkbookWriter:
    def __init__(self, template_path: Path, output_dir: Path) -> None:
        self.template_path = template_path
        self.output_dir = output_dir

    def _clear_single_customer_area(self, sheet) -> None:
        for cell in ["D1", "D2", "D4", "D5"]:
            sheet[cell] = ""
        for row in range(9, 22):
            sheet[f"D{row}"] = ""
            sheet[f"E{row}"] = ""

    def _clear_second_customer_area(self, sheet) -> None:
        for cell in ["H1", "H2", "H3", "H4", "H5"]:
            sheet[cell] = ""
        for row in range(9, 22):
            sheet[f"H{row}"] = ""
            sheet[f"I{row}"] = ""

    @staticmethod
    def _normalize_month_key(cell_value) -> str | None:
        if cell_value is None:
            return None
        if hasattr(cell_value, "strftime"):
            return cell_value.strftime("%Y-%m")
        return None

    def _write_monthly_units(self, sheet, fields: dict) -> None:
        monthly_units = fields.get("monthly_units") or {}
        for row in range(9, 21):
            month_key = self._normalize_month_key(sheet[f"C{row}"].value)
            if month_key in monthly_units:
                sheet[f"D{row}"] = monthly_units[month_key]

    def _write_explicit_month_map(self, sheet, fields: dict) -> None:
        monthly_units = fields.get("monthly_units") or {}
        if not monthly_units:
            return
        ordered = sorted(monthly_units.items())
        if len(ordered) > 13:
            ordered = ordered[-13:]
        for row in range(9, 22):
            sheet[f"C{row}"] = ""
            sheet[f"D{row}"] = ""
        start_row = 22 - len(ordered)
        for index, (month_key, value) in enumerate(ordered):
            row = start_row + index
            year, month = month_key.split("-")
            sheet[f"C{row}"] = datetime(int(year), int(month), 1)
            sheet[f"C{row}"].number_format = "mmmm yyyy"
            sheet[f"D{row}"] = value

    @staticmethod
    def _shift_month(year: int, month: int, delta: int) -> tuple[int, int]:
        total = (year * 12 + (month - 1)) + delta
        new_year = total // 12
        new_month = (total % 12) + 1
        return new_year, new_month

    def _write_monthly_series(self, sheet, fields: dict) -> None:
        series = fields.get("monthly_units_series") or []
        if not series:
            return

        due_date = fields.get("due_date")
        end_year = None
        end_month = None
        if due_date:
            try:
                parsed = datetime.strptime(due_date, "%d-%m-%Y")
                end_year = parsed.year
                end_month = parsed.month
            except ValueError:
                end_year = None
                end_month = None

        start_row = 21 - len(series)
        if start_row < 9:
            start_row = 9
            series = series[-12:]

        for index, value in enumerate(series):
            row = start_row + index
            sheet[f"D{row}"] = value

        if end_year and end_month:
            first_year, first_month = self._shift_month(end_year, end_month, -(len(series) - 1))
            for index, row in enumerate(range(start_row, start_row + len(series))):
                year, month = self._shift_month(first_year, first_month, index)
                sheet[f"C{row}"] = datetime(year, month, 1)
                sheet[f"C{row}"].number_format = "mmmm yyyy"

    @staticmethod
    def _enforce_minimum_panel_formula(sheet) -> None:
        sheet["D25"] = '=MAX(0.6,ROUNDUP(D24,0)*$C$7/1000)'
        sheet["D26"] = '=MAX(1,ROUNDUP(D25/$C$7*1000,0))'
        sheet["D29"] = "=SUM(25:25)"
        sheet["D30"] = "=SUM(26:26)"

    def write(self, fields: dict, source_path: Path, template_path: Path | None = None) -> Path:
        self.output_dir.mkdir(parents=True, exist_ok=True)
        workbook = openpyxl.load_workbook(template_path or self.template_path)
        sheet = workbook[workbook.sheetnames[0]]
        self._clear_single_customer_area(sheet)
        self._clear_second_customer_area(sheet)

        sheet["D1"] = fields.get("consumer_name") or "Unknown Consumer"
        if fields.get("consumer_no"):
            sheet["D2"] = fields["consumer_no"]
        if fields.get("fixed_charges") is not None:
            sheet["D3"] = fields["fixed_charges"]
        if fields.get("sanctioned_load_kw"):
            sheet["D4"] = fields["sanctioned_load_kw"]
        if fields.get("connection_type"):
            sheet["D5"] = fields["connection_type"]

        self._write_explicit_month_map(sheet, fields)
        self._write_monthly_units(sheet, fields)
        self._write_monthly_series(sheet, fields)
        if fields.get("units_consumed") is not None and not fields.get("monthly_units"):
            sheet["D20"] = fields["units_consumed"]
        if fields.get("bill_amount") is not None:
            sheet["E20"] = fields["bill_amount"]
            sheet["F20"] = "=(E20-$D$3)/D20"

        self._enforce_minimum_panel_formula(sheet)

        output_name = f"{source_path.stem}_filled.xlsx"
        output_path = self.output_dir / output_name
        workbook.save(output_path)
        return output_path
