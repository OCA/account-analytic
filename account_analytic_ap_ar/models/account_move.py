# Copyright 2024 ForgeFlow S.L.
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from collections import defaultdict

from odoo import api, models
from odoo.exceptions import UserError
from odoo.tools import frozendict

# Amounts of the needed terms, with the currency they are expressed in.
TERM_AMOUNT_FIELDS = {
    "balance": "company",
    "amount_currency": "move",
    "discount_balance": "company",
    "discount_amount_currency": "move",
}


class AccountMove(models.Model):
    _inherit = "account.move"

    @api.model
    def _get_term_analytic_key(self, analytic_distribution):
        """Hashable value of an analytic distribution, to be used in the keys
        of the payment term lines."""
        return frozendict(analytic_distribution) if analytic_distribution else False

    @api.depends("invoice_line_ids.analytic_distribution")
    def _compute_needed_terms(self):
        res = super()._compute_needed_terms()
        for move in self:
            if move.is_invoice(include_receipts=True) and move.needed_terms:
                move.needed_terms = move._split_needed_terms_by_analytic(
                    move.needed_terms
                )
                move._check_posted_term_analytic_split()
        return res

    def _check_posted_term_analytic_split(self):
        """The receivable/payable lines of a posted invoice cannot be created or
        deleted, so block any change of analytic distribution that would split
        them differently."""
        self.ensure_one()
        if self.state != "posted":
            return
        current = {
            self._get_term_analytic_key(line.analytic_distribution)
            for line in self.line_ids
            if line.display_type == "payment_term"
        }
        needed = {key.get("analytic_distribution") for key in self.needed_terms}
        if current != needed:
            raise UserError(
                self.env._(
                    "You cannot change the analytic distribution of the lines of "
                    "the posted invoice %s, as it would change how its "
                    "receivable/payable lines are split. Reset it to draft first.",
                    self.display_name,
                )
            )

    def _can_split_terms_by_analytic(self):
        """The early payment discount of the core expects a single
        receivable/payable line."""
        self.ensure_one()
        return not self.invoice_payment_term_id.early_discount

    def _get_analytic_term_weights(self):
        """Total amount of the invoice lines of each analytic distribution."""
        self.ensure_one()
        weights = defaultdict(float)
        for line in self.invoice_line_ids.filtered(
            lambda line: line.display_type == "product"
        ):
            key = self._get_term_analytic_key(line.analytic_distribution)
            weights[key] += line.price_total
        return weights

    def _split_needed_terms_by_analytic(self, needed_terms):
        """Split every payment term line by the analytic distribution of the
        invoice lines, in proportion to their amount (taxes included), and set
        that distribution on each of them."""
        self.ensure_one()
        currency = (
            self.currency_id or self.journal_id.currency_id or self.company_currency_id
        )
        weights = {
            key: weight
            for key, weight in self._get_analytic_term_weights().items()
            if not currency.is_zero(weight)
        }
        if not self._can_split_terms_by_analytic():
            weights = {False: sum(weights.values())} if len(weights) > 1 else weights
        total = sum(weights.values())
        if len(weights) <= 1 or currency.is_zero(total):
            analytic = next(iter(weights)) if len(weights) == 1 else False
            return {
                frozendict({**key, "analytic_distribution": analytic}): values
                for key, values in needed_terms.items()
            }
        currencies = {
            "company": self.company_currency_id,
            "move": currency,
        }
        groups = list(weights.items())
        split_terms = {}
        for key, values in needed_terms.items():
            remaining = {
                fname: values[fname] for fname in TERM_AMOUNT_FIELDS if fname in values
            }
            for index, (analytic, weight) in enumerate(groups):
                if index == len(groups) - 1:
                    amounts = remaining
                else:
                    amounts = {
                        fname: currencies[TERM_AMOUNT_FIELDS[fname]].round(
                            values[fname] * weight / total
                        )
                        for fname in remaining
                    }
                    remaining = {
                        fname: amount - amounts[fname]
                        for fname, amount in remaining.items()
                    }
                split_key = frozendict({**key, "analytic_distribution": analytic})
                split_terms[split_key] = {**values, **amounts}
        return split_terms
