# Copyright 2026 Coopdevs - Quim Rebull
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

{
    "name": "Analytic Plan Levels Dashboard",
    "summary": "Monthly revenue and expenses of the analytic plan hierarchy",
    "version": "18.0.1.0.0",
    "category": "Accounting/Analytic",
    "website": "https://github.com/OCA/account-analytic",
    "author": "Coopdevs, Odoo Community Association (OCA)",
    "maintainers": ["QuiJoQuim"],
    "license": "AGPL-3",
    "development_status": "Beta",
    "depends": [
        "account_analytic_plan_level",
        "spreadsheet_dashboard",
    ],
    "data": [
        "views/account_analytic_line_views.xml",
        "views/res_config_settings_views.xml",
        "data/dashboards.xml",
    ],
    "assets": {
        "web.assets_tests": [
            "account_analytic_plan_level_dashboard/static/tests/tours/*.esm.js",
        ],
    },
    "pre_init_hook": "pre_init_hook",
    "installable": True,
    "application": False,
}
