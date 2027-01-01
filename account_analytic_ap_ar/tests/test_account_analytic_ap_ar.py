# Copyright 2024 ForgeFlow S.L.
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).
from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import Form, tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestAccountAnalyticApAr(AccountTestInvoicingCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.user.group_ids += cls.env.ref("analytic.group_analytic_accounting")
        cls.analytic_plan = cls.env["account.analytic.plan"].create(
            {"name": "Projects"}
        )
        cls.analytic_account1 = cls.env["account.analytic.account"].create(
            {"name": "test_analytic_account 1", "plan_id": cls.analytic_plan.id}
        )
        cls.analytic_account2 = cls.env["account.analytic.account"].create(
            {"name": "test_analytic_account 2", "plan_id": cls.analytic_plan.id}
        )
        cls.distribution1 = {str(cls.analytic_account1.id): 100.0}
        cls.distribution2 = {str(cls.analytic_account2.id): 100.0}

    def _create_invoice(self, analytic_per_line, move_type="out_invoice"):
        invoice_form = Form(
            self.env["account.move"].with_context(default_move_type=move_type)
        )
        invoice_form.partner_id = self.partner_a
        invoice_form.invoice_date = "2024-01-01"
        invoice_form.invoice_payment_term_id = self.pay_terms_a
        for product, distribution in analytic_per_line:
            with invoice_form.invoice_line_ids.new() as line_form:
                line_form.product_id = product
                if distribution:
                    line_form.analytic_distribution = distribution
        return invoice_form.save()

    def _ap_ar_lines(self, invoice):
        return invoice.line_ids.filtered(
            lambda line: line.display_type == "payment_term"
        )

    def _assert_split(self, invoice):
        """Each AR/AP line carries the total of the invoice lines of its
        analytic distribution, taxes included."""
        ap_ar_lines = self._ap_ar_lines(invoice)
        sign = invoice.direction_sign
        expected = {}
        for line in invoice.invoice_line_ids:
            key = tuple(sorted((line.analytic_distribution or {}).items()))
            expected[key] = expected.get(key, 0.0) + line.price_total
        self.assertEqual(len(ap_ar_lines), len(expected))
        for key, amount in expected.items():
            term_line = ap_ar_lines.filtered(
                lambda line, key=key: tuple(
                    sorted((line.analytic_distribution or {}).items())
                )
                == key
            )
            self.assertEqual(len(term_line), 1)
            self.assertAlmostEqual(term_line.amount_currency, -sign * amount, places=2)
        self.assertAlmostEqual(
            sum(ap_ar_lines.mapped("amount_currency")),
            -sign * invoice.amount_total,
            places=2,
        )

    def test_01_one_analytic_per_receivable_line(self):
        invoice = self._create_invoice(
            [
                (self.product_a, self.distribution1),
                (self.product_b, self.distribution2),
                (self.product_a, False),
            ]
        )
        self._assert_split(invoice)
        invoice.action_post()
        self.assertEqual(invoice.state, "posted")
        self._assert_split(invoice)

    def test_02_no_split_when_same_analytic_line(self):
        invoice = self._create_invoice(
            [
                (self.product_a, self.distribution2),
                (self.product_b, self.distribution2),
            ]
        )
        ap_ar_lines = self._ap_ar_lines(invoice)
        self.assertEqual(len(ap_ar_lines), 1)
        self.assertEqual(ap_ar_lines.analytic_distribution, self.distribution2)
        self.assertAlmostEqual(ap_ar_lines.balance, invoice.amount_total, places=2)

    def test_03_no_analytic(self):
        invoice = self._create_invoice([(self.product_a, False)])
        ap_ar_lines = self._ap_ar_lines(invoice)
        self.assertEqual(len(ap_ar_lines), 1)
        self.assertFalse(ap_ar_lines.analytic_distribution)

    def test_04_vendor_bill_and_update(self):
        invoice = self._create_invoice(
            [
                (self.product_a, self.distribution1),
                (self.product_b, self.distribution2),
            ],
            move_type="in_invoice",
        )
        self._assert_split(invoice)
        # Moving every line to the same analytic account merges the AP lines
        invoice.write(
            {
                "invoice_line_ids": [
                    Command.update(
                        line.id, {"analytic_distribution": self.distribution1}
                    )
                    for line in invoice.invoice_line_ids
                ]
            }
        )
        ap_ar_lines = self._ap_ar_lines(invoice)
        self.assertEqual(len(ap_ar_lines), 1)
        self.assertEqual(ap_ar_lines.analytic_distribution, self.distribution1)
        self.assertAlmostEqual(ap_ar_lines.balance, -invoice.amount_total, places=2)

    def test_05_payment_term_installments(self):
        invoice = self._create_invoice(
            [
                (self.product_a, self.distribution1),
                (self.product_b, self.distribution2),
            ]
        )
        invoice.invoice_payment_term_id = self.pay_terms_b
        ap_ar_lines = self._ap_ar_lines(invoice)
        installments = len(set(ap_ar_lines.mapped("date_maturity")))
        self.assertGreater(installments, 1)
        self.assertEqual(len(ap_ar_lines), 2 * installments)
        self.assertAlmostEqual(
            sum(ap_ar_lines.mapped("balance")), invoice.amount_total, places=2
        )
        invoice.action_post()
        self.assertEqual(invoice.state, "posted")

    def _register_payment(self, invoice, **vals):
        return (
            self.env["account.payment.register"]
            .with_context(active_model="account.move", active_ids=invoice.ids)
            .create(vals)
        )

    def test_06_early_payment_discount(self):
        pay_term = self.env["account.payment.term"].create(
            {
                "name": "2% 10 days, 30 days",
                "early_discount": True,
                "discount_percentage": 2.0,
                "discount_days": 10,
                "line_ids": [
                    Command.create(
                        {"value": "percent", "value_amount": 100.0, "nb_days": 30}
                    )
                ],
            }
        )
        invoice = self._create_invoice(
            [
                (self.product_a, self.distribution1),
                (self.product_b, self.distribution2),
            ]
        )
        invoice.invoice_payment_term_id = pay_term
        invoice.action_post()
        # The early payment discount of the core expects a single line.
        self.assertEqual(len(self._ap_ar_lines(invoice)), 1)
        self.assertFalse(self._ap_ar_lines(invoice).analytic_distribution)
        wizard = self._register_payment(invoice, payment_date=invoice.invoice_date)
        self.assertAlmostEqual(
            wizard.amount,
            sum(self._ap_ar_lines(invoice).mapped("discount_amount_currency")),
            places=2,
        )
        wizard._create_payments()
        self.assertEqual(invoice.payment_state, "paid")

    def test_07_payment_wizard_same_due_date(self):
        pay_term = self.env["account.payment.term"].create(
            {
                "name": "30 days",
                "line_ids": [
                    Command.create(
                        {"value": "percent", "value_amount": 100.0, "nb_days": 30}
                    )
                ],
            }
        )
        invoice = self._create_invoice(
            [
                (self.product_a, self.distribution1),
                (self.product_b, self.distribution2),
            ]
        )
        invoice.invoice_payment_term_id = pay_term
        invoice.action_post()
        self.assertEqual(len(self._ap_ar_lines(invoice)), 2)
        wizard = self._register_payment(invoice, payment_date=invoice.invoice_date)
        self.assertEqual(wizard.installments_mode, "full")
        self.assertAlmostEqual(wizard.amount, invoice.amount_total, places=2)
        wizard._create_payments()
        self.assertEqual(invoice.payment_state, "paid")

    def test_08_posted_invoice_analytic_change(self):
        invoice = self._create_invoice(
            [
                (self.product_a, self.distribution1),
                (self.product_b, self.distribution2),
            ]
        )
        invoice.action_post()
        line = invoice.invoice_line_ids.filtered(
            lambda line: line.analytic_distribution == self.distribution2
        )
        with self.assertRaisesRegex(UserError, "Reset it to draft first"):
            line.analytic_distribution = self.distribution1

    def test_09_payment_wizard_negative_line(self):
        analytic_account3 = self.env["account.analytic.account"].create(
            {"name": "test_analytic_account 3", "plan_id": self.analytic_plan.id}
        )
        invoice_form = Form(
            self.env["account.move"].with_context(default_move_type="out_invoice")
        )
        invoice_form.partner_id = self.partner_a
        invoice_form.invoice_date = "2024-01-01"
        invoice_form.invoice_payment_term_id = self.env.ref(
            "account.account_payment_term_30days"
        )
        for price, distribution in (
            (1000.0, self.distribution1),
            (-1000.0, self.distribution2),
            (500.0, {str(analytic_account3.id): 100.0}),
        ):
            with invoice_form.invoice_line_ids.new() as line_form:
                line_form.product_id = self.product_a
                line_form.price_unit = price
                line_form.analytic_distribution = distribution
        invoice = invoice_form.save()
        invoice.action_post()
        self.assertEqual(len(self._ap_ar_lines(invoice)), 3)
        wizard = self._register_payment(invoice, payment_date=invoice.invoice_date)
        self.assertAlmostEqual(wizard.amount, invoice.amount_total, places=2)
        wizard._create_payments()
        self.assertEqual(invoice.payment_state, "paid")
