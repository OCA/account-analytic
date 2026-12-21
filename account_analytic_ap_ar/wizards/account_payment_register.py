# Copyright 2024 ForgeFlow S.L.
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import models


class AccountPaymentRegister(models.TransientModel):
    _inherit = "account.payment.register"

    def _get_total_amounts_to_pay(self, batch_results):
        """The core takes every receivable/payable line as an installment, and
        only proposes the first one due. An invoice split by analytic
        distribution has several lines per due date: propose all of them."""
        res = super()._get_total_amounts_to_pay(batch_results)
        if res["epd_applied"]:
            return res
        all_lines = self.env["account.move.line"]
        for batch_result in batch_results:
            all_lines |= batch_result["lines"]
        proposed = res["lines"]
        next_payment_date = self._get_next_payment_date_in_context()
        missing = []
        for lines in all_lines.grouped("move_id").values():
            dates = {
                line.date_maturity
                for line in lines & proposed
                if line.display_type == "payment_term"
            }
            if not dates:
                continue
            installments = lines._get_installments_data(
                payment_currency=self.currency_id,
                payment_date=self.payment_date,
                next_payment_date=next_payment_date,
            )
            missing += [
                installment
                for installment in installments
                if installment["type"] == "next"
                and installment["line"] not in proposed
                and installment["line"].date_maturity in dates
            ]
        if missing:
            amount = abs(self._convert_to_wizard_currency(missing))
            res["amount_by_default"] += amount
            res["amount_for_difference"] += amount
            for installment in missing:
                res["lines"] |= installment["line"]
        return res
