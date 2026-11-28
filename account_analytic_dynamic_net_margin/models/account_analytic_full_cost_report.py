# Copyright 2026 Coopdevs - Quim Rebull
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from collections import defaultdict

from odoo import fields, models
from odoo.tools import SQL

from .account_analytic_plan import FULL_COST_ROLES


class AccountAnalyticFullCostReport(models.Model):
    """Full cost of the analytic lines as it would have been computed at the
    ``analysis_date`` given in the context (today by default).

    The multipliers are computed on the fly for that date, with the same
    algorithm as the stored ones, so nothing is stored and the analytic lines
    are left untouched."""

    _name = "account.analytic.full.cost.report"
    _description = "Historical Net Margin Analysis"
    _auto = False
    _order = "date desc, id desc"
    _depends = {
        "account.analytic.line": ["amount", "date", "company_id", "account_id"],
        "account.analytic.account": ["plan_id"],
        "account.analytic.plan": ["parent_id", "full_cost_role"],
        "res.company": [
            "full_cost_plan_id",
            "full_cost_period",
            "full_cost_weight_basis",
            "full_cost_window_days",
        ],
    }

    line_id = fields.Many2one("account.analytic.line", readonly=True)
    analysis_date = fields.Date(readonly=True)
    window_start = fields.Date(readonly=True)
    company_id = fields.Many2one("res.company", readonly=True)
    currency_id = fields.Many2one(related="company_id.currency_id")
    date = fields.Date(readonly=True)
    account_id = fields.Many2one("account.analytic.account", readonly=True)
    # Labelled for the analysis by activity: summed by plan, the amount is the
    # direct margin and the full cost amount the net margin
    amount = fields.Monetary(string="Direct Margin", readonly=True)
    full_cost_amount = fields.Monetary(string="Net Margin", readonly=True)
    full_cost_delta = fields.Monetary(
        string="Allocated Support Cost",
        readonly=True,
        help="Net margin minus direct margin: the support cost allocated to "
        "the productive plans (negative), or moved out of the reproductive "
        "ones (positive). It adds up to zero.",
    )
    full_cost_role = fields.Selection(FULL_COST_ROLES, readonly=True)
    full_cost_multiplier = fields.Float(readonly=True)

    def _get_analysis_date(self):
        return fields.Date.to_date(
            self.env.context.get("full_cost_analysis_date")
        ) or fields.Date.context_today(self)

    def _get_line_account_query(self, companies):
        """(line_id, account_id) of the analytic lines of the companies, with
        their analytic account in the analysed dimension of their company."""
        line_model = self.env["account.analytic.line"]
        company_ids_by_fname = defaultdict(list)
        for company in companies:
            plan = company._get_full_cost_plan()
            if plan:
                company_ids_by_fname[plan._column_name()].append(company.id)
        if not company_ids_by_fname:
            return SQL("SELECT NULL::int AS line_id, NULL::int AS account_id LIMIT 0")
        # Plan columns are created dynamically, so they are not in _depends
        line_model.flush_model(list(company_ids_by_fname))
        return SQL(" UNION ALL ").join(
            SQL(
                "SELECT id AS line_id, %(col)s AS account_id "
                "FROM account_analytic_line "
                "WHERE %(col)s IS NOT NULL AND company_id IN %(company_ids)s",
                col=SQL.identifier(fname),
                company_ids=tuple(company_ids),
            )
            for fname, company_ids in company_ids_by_fname.items()
        )

    def _get_plan_rates_query(self, companies, analysis_date):
        """VALUES of (company, plan, role, multiplier) as computed on the
        analysis date, for every company and plan."""
        plan_model = self.env["account.analytic.plan"].sudo()
        rows = []
        for company in companies:
            roles = plan_model._get_full_cost_roles(company)
            multipliers = plan_model._compute_full_cost_multipliers(
                company, analysis_date
            )
            rows += [
                SQL("(%s, %s, %s, %s::float)", company.id, plan_id, role, value)
                for plan_id, role in roles.items()
                for value in [multipliers[plan_id]]
            ]
        if not rows:
            return SQL(
                "SELECT NULL::int, NULL::int, NULL::varchar, NULL::float LIMIT 0"
            )
        return SQL("VALUES %s", SQL(", ").join(rows))

    def _get_readable_lines_condition(self):
        """Only show the analytic lines the user can read: the report is a
        SQL view, so the record rules of the analytic lines would not apply.
        The multipliers are still computed with all the lines."""
        if self.env.su:
            return SQL("TRUE")
        readable = self.env["account.analytic.line"]._search([])
        return SQL("line.id IN %s", readable.subselect())

    @property
    def _table_query(self):
        analysis_date = self._get_analysis_date()
        plan_model = self.env["account.analytic.plan"]
        # Other companies are filtered out by the record rule anyway
        companies = self.env.companies.sudo()
        windows = SQL(", ").join(
            SQL(
                "(%s, %s::date, %s::date, %s, %s)",
                company.id,
                analysis_date,
                plan_model._get_full_cost_period_start(company, analysis_date),
                company.full_cost_weight_basis or "expenses",
                company.currency_id.decimal_places,
            )
            for company in companies
        )
        return SQL(
            """
            WITH
            company_dates (
                company_id, analysis_date, window_start, weight_basis, digits
            ) AS (VALUES %(windows)s),
            plan_rate (company_id, plan_id, full_cost_role, full_cost_multiplier)
                AS (%(plan_rates)s),
            window_line AS (
                SELECT line.*
                FROM account_analytic_line line
                JOIN company_dates dates
                    ON line.company_id = dates.company_id
                    AND line.date >= dates.window_start
                    AND line.date <= dates.analysis_date
                WHERE %(readable_lines)s
            ),
            line_account AS (%(line_account)s),
            line_rate AS (
                SELECT
                    line.id AS line_id,
                    COALESCE(rate.full_cost_role, 'not_analyzed') AS full_cost_role,
                    COALESCE(rate.full_cost_multiplier, 1.0) AS full_cost_multiplier
                FROM window_line line
                LEFT JOIN line_account ON line_account.line_id = line.id
                LEFT JOIN account_analytic_account account
                    ON account.id = line_account.account_id
                LEFT JOIN plan_rate rate
                    ON rate.company_id = line.company_id
                    AND rate.plan_id = account.plan_id
            ),
            line_value AS (
                SELECT
                    line.id AS line_id,
                    CASE
                        WHEN rate.full_cost_role = 'reproductive' THEN 0.0
                        WHEN rate.full_cost_role = 'productive'
                            AND (
                                (dates.weight_basis = 'revenue' AND line.amount > 0)
                                OR (dates.weight_basis != 'revenue' AND line.amount < 0)
                            )
                            THEN rate.full_cost_multiplier
                        ELSE 1.0
                    END AS full_cost_multiplier
                FROM window_line line
                JOIN company_dates dates ON dates.company_id = line.company_id
                JOIN line_rate rate ON rate.line_id = line.id
            )
            SELECT
                line.id AS id,
                line.id AS line_id,
                dates.analysis_date,
                dates.window_start,
                line.company_id,
                line.date,
                line.account_id,
                line.amount,
                -- Rounded as the stored full cost amount of the lines
                ROUND(
                    line.amount * value.full_cost_multiplier::numeric, dates.digits
                ) AS full_cost_amount,
                ROUND(
                    line.amount * value.full_cost_multiplier::numeric, dates.digits
                ) - line.amount AS full_cost_delta,
                rate.full_cost_role,
                value.full_cost_multiplier
            FROM window_line line
            JOIN company_dates dates ON dates.company_id = line.company_id
            JOIN line_rate rate ON rate.line_id = line.id
            JOIN line_value value ON value.line_id = line.id
            """,
            windows=windows,
            plan_rates=self._get_plan_rates_query(companies, analysis_date),
            readable_lines=self._get_readable_lines_condition(),
            line_account=self._get_line_account_query(companies),
        )
