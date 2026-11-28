# Copyright 2026 Coopdevs - Quim Rebull
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

{
    "name": "Analytic Dynamic Net Margin",
    "summary": "Net margin of analytic activities with a dynamic full cost",
    "version": "18.0.1.0.0",
    "category": "Accounting/Analytic",
    "website": "https://github.com/OCA/account-analytic",
    "author": "Coopdevs, Odoo Community Association (OCA)",
    "maintainers": ["QuiJoQuim"],
    "license": "AGPL-3",
    "development_status": "Beta",
    "depends": [
        "account",
    ],
    "data": [
        "security/ir.model.access.csv",
        "security/account_analytic_full_cost_report_security.xml",
        "views/account_analytic_plan_views.xml",
        "views/account_analytic_line_views.xml",
        "wizard/account_analytic_full_cost_recompute_wizard_views.xml",
        "views/res_config_settings_views.xml",
        "wizard/account_analytic_full_cost_analysis_wizard_views.xml",
        "views/account_analytic_full_cost_report_views.xml",
        "data/ir_cron_data.xml",
    ],
    "demo": [
        "demo/res_company_demo.xml",
        "demo/account_analytic_plan_demo.xml",
        "demo/account_analytic_account_demo.xml",
        "demo/account_analytic_line_demo.xml",
    ],
    "post_init_hook": "post_init_hook",
    "installable": True,
    "application": False,
}
