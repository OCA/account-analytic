# Copyright 2026 Coopdevs - Quim Rebull
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import io
import json
import zipfile
from datetime import date

import openpyxl

from odoo import http
from odoo.tests import HttpCase, tagged

EXPORT_URL = "/account_analytic_plan_level_xlsx/pivot/export_xlsx"


def export_table(model, export_info=None):
    """A table as the analytic pivot sends it: a plan of level 1, one of its
    accounts and the total."""
    return {
        "model": model,
        "title": "Monthly Analytics",
        "col_group_headers": [[{"title": "Total", "width": 1, "height": 1}]],
        "measure_headers": [
            {"title": "Amount", "width": 1, "height": 1, "is_bold": True}
        ],
        "origin_headers": [],
        "measure_count": 1,
        "origin_count": 1,
        "rows": [
            {
                "title": "Total",
                "indent": 0,
                "analytic_level": 0,
                "values": [{"value": -50.0, "is_bold": True}],
            },
            {
                "title": "Project / Export Plan",
                "indent": 1,
                "analytic_level": 1,
                "values": [{"value": -50.0, "is_bold": False}],
            },
            {
                "title": "Export Account",
                "indent": 2,
                "analytic_level": 0,
                "values": [{"value": -50.0, "is_bold": False}],
            },
        ],
        "export_info": export_info
        or {
            "domain": [],
            "facets": [
                {"field": "analytic_plan_level_1_id", "values": ["Export Plan"]}
            ],
            "panel": [{"field": "analytic_plan_id", "id": 1, "name": "Project"}],
        },
    }


class PivotExportCase(HttpCase):
    def export(self, table):
        workbook = self.export_workbook(table)
        strings = workbook.read("xl/sharedStrings.xml").decode()
        styles = workbook.read("xl/styles.xml").decode()
        return strings, styles

    def export_workbook(self, table):
        return zipfile.ZipFile(io.BytesIO(self.export_content(table)))

    def export_content(self, table, url=EXPORT_URL, status=200):
        self.authenticate("admin", "admin")
        response = self.url_open(
            url,
            data={
                "data": json.dumps(table),
                "csrf_token": http.Request.csrf_token(self),
            },
        )
        self.assertEqual(response.status_code, status, response.text[:500])
        return response.content


@tagged("post_install", "-at_install")
class TestPivotExport(PivotExportCase):
    def test_export_has_context_and_colors(self):
        Plan = self.env["account.analytic.plan"]
        root, _other_plans = Plan._get_all_plans()
        account = self.env["account.analytic.account"].create(
            {"name": "Export Account", "plan_id": root.id}
        )
        self.env["account.analytic.line"].create(
            [
                {
                    "name": "Export",
                    "account_id": account.id,
                    "amount": -10.0,
                    "date": date(2026, 2, 3),
                },
                {
                    "name": "Export",
                    "account_id": account.id,
                    "amount": -40.0,
                    "date": date(2026, 9, 28),
                },
            ]
        )
        table = export_table("account.analytic.line")
        table["export_info"]["domain"] = [("name", "=", "Export")]
        strings, styles = self.export(table)

        for text in (
            "Monthly Analytics",
            "Exported",
            f"{self.env.ref('base.user_admin').name}, ",
            "Analytic plans",
            "Project, Export Plan",
            "Period",
            "02/03/2026 - 09/28/2026",
            "Project / Export Plan",
            "Export Account",
        ):
            self.assertIn(text, strings)
        # Nothing else: groupings and measures are not part of it
        self.assertNotIn("Measures", strings)
        # The level 1 plan row is shaded as on the screen
        self.assertIn("B3D8DA", styles)

    def test_no_plan_filter_means_all_plans(self):
        table = export_table(
            "account.analytic.line", {"domain": [], "facets": [], "panel": []}
        )
        strings, _styles = self.export(table)

        self.assertIn("All", strings)

    def test_texts_are_not_written_as_formulas(self):
        table = export_table("account.analytic.line")
        formula = '=HYPERLINK("https://example.com","Click")'
        table["rows"][2]["title"] = formula
        workbook = self.export_workbook(table)

        sheet = workbook.read("xl/worksheets/sheet1.xml").decode()
        self.assertNotIn("<f>", sheet)
        self.assertIn("=HYPERLINK", workbook.read("xl/sharedStrings.xml").decode())

    def assertSameTableAsStandardExport(self, table):
        """The table is written as the standard pivot export of Odoo writes
        it, below the header block. Only the row titles differ: the standard
        export indents them with spaces, this one with the cell format."""
        ours = openpyxl.load_workbook(io.BytesIO(self.export_content(table))).active
        standard = openpyxl.load_workbook(
            io.BytesIO(self.export_content(table, url="/web/pivot/export_xlsx"))
        ).active
        offset = ours.max_row - standard.max_row
        self.assertGreater(offset, 0)
        self.assertEqual(ours.max_column, standard.max_column)
        for row in standard.iter_rows():
            for cell in row:
                value = cell.value
                if cell.column == 1 and isinstance(value, str):
                    value = value.strip()
                self.assertEqual(
                    ours.cell(cell.row + offset, cell.column).value,
                    value,
                    f"Cell {cell.coordinate} of the standard export",
                )

    def test_nested_column_groups(self):
        """Two levels of column groups: the columns that are not split span
        both header rows, so they leave an empty cell below them."""
        table = export_table("account.analytic.line")
        table["col_group_headers"] = [
            [
                {"title": "2024", "width": 1, "height": 2},
                {"title": "2025", "width": 2, "height": 1},
                {"title": "Total", "width": 1, "height": 2},
            ],
            [
                {"title": "January", "width": 1, "height": 1},
                {"title": "February", "width": 1, "height": 1},
            ],
        ]
        table["measure_headers"] = [
            {"title": "Amount", "width": 1, "height": 1, "is_bold": False}
        ] * 4
        for row in table["rows"]:
            row["values"] = [
                {"value": -10.0},
                {"value": -20.0},
                {"value": -30.0},
                {"value": -60.0},
            ]
        self.assertSameTableAsStandardExport(table)

    def test_comparison_columns(self):
        """With a comparison, every measure has the two periods and their
        variation."""
        table = export_table("account.analytic.line")
        table["measure_count"] = 2
        table["origin_count"] = 2
        table["col_group_headers"] = [[{"title": "Total", "width": 6, "height": 1}]]
        table["measure_headers"] = [
            {"title": "Revenue", "width": 3, "height": 1, "is_bold": False},
            {"title": "Expenses", "width": 3, "height": 1, "is_bold": False},
        ]
        table["origin_headers"] = [
            {"title": "2025", "is_bold": False},
            {"title": "2024", "is_bold": False},
            {"title": "Variation", "is_bold": True},
        ] * 2
        for row in table["rows"]:
            row["values"] = [
                {"value": 80.0},
                {"value": 60.0},
                {"value": 0.33},
                {"value": -50.0},
                {"value": -40.0},
                {"value": 0.25},
            ]
        self.assertSameTableAsStandardExport(table)

    def test_nothing_to_export(self):
        self.export_content({}, status=422)
