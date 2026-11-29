# Copyright 2026 Coopdevs - Quim Rebull
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

{
    "name": "Analytic Plan Levels XLSX Export",
    "summary": "Export the analytic plan level pivot with its context and shading",
    "version": "18.0.1.0.0",
    "category": "Accounting/Analytic",
    "website": "https://github.com/OCA/account-analytic",
    "author": "Coopdevs, Odoo Community Association (OCA)",
    "maintainers": ["QuiJoQuim"],
    "license": "AGPL-3",
    "development_status": "Beta",
    "depends": [
        "account_analytic_plan_level",
    ],
    "assets": {
        # Pivot views are lazy loaded
        "web.assets_backend_lazy": [
            "account_analytic_plan_level_xlsx/static/src/views/*.esm.js",
        ],
        "web.assets_tests": [
            "account_analytic_plan_level_xlsx/static/tests/tours/*.esm.js",
        ],
    },
    "installable": True,
    "application": False,
}
