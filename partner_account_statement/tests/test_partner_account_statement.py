# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from datetime import timedelta

from odoo import fields
from odoo.exceptions import AccessError
from odoo.tests import new_test_user, tagged

from .common import PartnerAccountStatementCommon

REPORT = "partner_account_statement.report_partner_account_statement"


@tagged("post_install", "-at_install")
class TestPartnerAccountStatement(PartnerAccountStatementCommon):
    # -- Comprobantes abiertos ---------------------------------------------
    def test_blocks_per_currency(self):
        """Una factura vencida en moneda local y otra a vencer en moneda extranjera."""
        local = self._statement_invoice(amount=1000.0, days_ago=10)
        foreign = self._statement_invoice(
            amount=500.0, term=self.term_30, currency=self.foreign_currency
        )
        data = self._data()
        self.assertEqual(
            [b["currency_id"] for b in data["blocks"]],
            [self.company.currency_id.id, self.foreign_currency.id],
            "Un bloque por moneda, primero la de la compañía",
        )
        local_block, foreign_block = data["blocks"]
        self.assertAlmostEqual(local_block["totals"]["invoiced"], local.amount_total)
        self.assertAlmostEqual(local_block["totals"]["overdue"], local.amount_total)
        self.assertAlmostEqual(local_block["totals"]["not_due"], 0.0)
        self.assertEqual(local_block["open_items"][0]["state"], "overdue")
        self.assertEqual(local_block["open_items"][0]["days_overdue"], 10)
        # El bloque extranjero queda en su moneda, sin convertir.
        self.assertAlmostEqual(foreign_block["totals"]["invoiced"], foreign.amount_total)
        self.assertAlmostEqual(foreign_block["totals"]["overdue"], 0.0)
        self.assertEqual(foreign_block["open_items"][0]["state"], "due")
        self.assertIn(self.foreign_currency.name, foreign_block["totals_fmt"]["total"])
        self.assertIn(self.company.currency_id.name, local_block["totals_fmt"]["total"])

    def test_credit_reduces_invoiced_balance(self):
        """Una nota de crédito sin aplicar entra en negativo y resta del saldo."""
        invoice = self._statement_invoice(amount=1000.0)
        refund = self._statement_invoice(amount=300.0, move_type="out_refund")
        block = self._block()
        credits = [row for row in block["open_items"] if row["state"] == "credit"]
        self.assertEqual(len(credits), 1)
        self.assertAlmostEqual(credits[0]["amount"], -refund.amount_total)
        self.assertFalse(credits[0]["due_date"])
        self.assertAlmostEqual(
            block["totals"]["invoiced"], invoice.amount_total - refund.amount_total
        )
        self.assertAlmostEqual(block["totals"]["overdue"], 0.0)

    def test_child_contact_is_included(self):
        """Lo facturado a un contacto hijo figura en el contacto comercial."""
        invoice = self._statement_invoice(amount=800.0, partner=self.contact)
        self.assertAlmostEqual(self._block()["totals"]["invoiced"], invoice.amount_total)
        self.assertAlmostEqual(
            self._block(partner=self.contact)["totals"]["invoiced"], invoice.amount_total
        )

    def test_other_company_is_excluded(self):
        """Cada compañía ve solo sus comprobantes."""
        invoice = self._statement_invoice(amount=1000.0)
        other_company = self.company_data_2["company"]
        other_invoice = self._statement_invoice(amount=250.0, company=other_company)
        self.assertAlmostEqual(self._block()["totals"]["invoiced"], invoice.amount_total)
        other_block = self._block(
            currency=other_company.currency_id,
            partner=self.customer.with_company(other_company),
        )
        self.assertAlmostEqual(other_block["totals"]["invoiced"], other_invoice.amount_total)

    # -- Entregado pendiente de facturar ------------------------------------
    def test_delivered_not_invoiced(self):
        """Lo entregado sin factura aparece con impuestos y sin contar como vencido."""
        order = self._statement_order(delivered=4.0)
        expected = order.order_line.price_total / 10.0 * 4.0
        self.assertGreater(expected, 400.0, "El importe incluye impuestos")
        block = self._block()
        self.assertFalse(block["open_items"])
        self.assertEqual(len(block["deliveries"]), 1)
        delivery = block["deliveries"][0]
        self.assertAlmostEqual(delivery["amount"], expected)
        self.assertEqual(delivery["order_id"], order.id)
        self.assertAlmostEqual(delivery["quantity"], 4.0)
        self.assertAlmostEqual(block["totals"]["to_invoice"], expected)
        self.assertAlmostEqual(block["totals"]["overdue"], 0.0)
        self.assertAlmostEqual(block["totals"]["total"], expected)

    def test_nothing_delivered(self):
        self._statement_order(delivered=0.0)
        self.assertFalse(self._data()["blocks"])

    def test_draft_invoice_keeps_it_pending(self):
        """Con la factura en borrador, lo entregado sigue pendiente de facturar."""
        order = self._statement_order(delivered=4.0)
        self._invoice_order(order, post=False)
        block = self._block()
        self.assertFalse(block["open_items"])
        self.assertEqual(len(block["deliveries"]), 1)
        self.assertAlmostEqual(block["deliveries"][0]["quantity"], 4.0)

    def test_posted_invoice_moves_it_to_open_items(self):
        """Con la factura publicada pasa de pendiente a comprobante abierto."""
        order = self._statement_order(delivered=4.0)
        invoice = self._invoice_order(order)
        block = self._block()
        self.assertFalse(block["deliveries"])
        self.assertAlmostEqual(block["totals"]["invoiced"], invoice.amount_total)
        self.assertAlmostEqual(block["totals"]["to_invoice"], 0.0)

    def test_partial_invoice(self):
        """Si se entrega más después de facturar, solo la diferencia queda pendiente."""
        order = self._statement_order(delivered=4.0)
        self._invoice_order(order)
        order.order_line.qty_delivered = 7.0
        delivery = self._block()["deliveries"][0]
        self.assertAlmostEqual(delivery["quantity"], 3.0)
        self.assertAlmostEqual(delivery["amount"], order.order_line.price_total / 10.0 * 3.0)

    def test_credit_note_returns_quantity_to_pending(self):
        """La nota de crédito de la factura devuelve la cantidad a pendiente."""
        order = self._statement_order(delivered=4.0)
        invoice = self._invoice_order(order)
        refund = invoice._reverse_moves([{"invoice_date": self.today}])
        refund.action_post()
        deliveries = self._block()["deliveries"]
        self.assertEqual(len(deliveries), 1)
        self.assertAlmostEqual(deliveries[0]["quantity"], 4.0)

    def test_foreign_currency_order(self):
        """Lo entregado va en la moneda de la orden."""
        order = self._statement_order(delivered=2.0, pricelist=self.foreign_pricelist)
        self.assertEqual(order.currency_id, self.foreign_currency)
        block = self._block(currency=self.foreign_currency)
        self.assertAlmostEqual(
            block["totals"]["to_invoice"], order.order_line.price_total / 10.0 * 2.0
        )
        self.assertEqual(len(self._data()["blocks"]), 1)

    def test_down_payment_is_not_a_delivery(self):
        """El anticipo no figura como entregado pendiente de facturar."""
        order = self._statement_order(delivered=4.0)
        wizard = (
            self.env["sale.advance.payment.inv"]
            .with_context(active_model="sale.order", active_ids=order.ids)
            .create({"advance_payment_method": "percentage", "amount": 50.0})
        )
        wizard.create_invoices()
        order.invoice_ids.action_post()
        self.assertTrue(order.order_line.filtered("is_downpayment"))
        deliveries = self._block()["deliveries"]
        self.assertEqual(len(deliveries), 1)
        self.assertAlmostEqual(deliveries[0]["quantity"], 4.0)

    # -- Vencimiento estimado y alerta --------------------------------------
    def test_estimated_due_date(self):
        """Hoy + plazo de la orden; sin fecha si el plazo es inmediato o no hay plazo."""
        with_term = self._statement_order(term=self.term_30)
        immediate = self._statement_order(term=self.term_immediate)
        without_term = self._statement_order()
        without_term.payment_term_id = False
        due_by_order = {row["order_id"]: row["due_date"] for row in self._block()["deliveries"]}
        self.assertEqual(
            due_by_order[with_term.id],
            fields.Date.to_string(self.today + timedelta(days=30)),
        )
        self.assertFalse(due_by_order[immediate.id])
        self.assertFalse(due_by_order[without_term.id])
        self.assertTrue(self._data()["has_estimated_due"])

    def test_days_without_invoice_alert(self):
        """Se resaltan las entregas que superan el umbral de la compañía."""
        self.company.account_statement_alert_days = 15
        old = self._statement_order()
        old.date_order = fields.Datetime.now() - timedelta(days=20)
        recent = self._statement_order()
        rows = {row["order_id"]: row for row in self._block()["deliveries"]}
        self.assertEqual(rows[old.id]["days"], 20)
        self.assertTrue(rows[old.id]["alert"])
        self.assertFalse(rows[recent.id]["alert"])
        self.company.account_statement_alert_days = 0
        rows = {row["order_id"]: row for row in self._block()["deliveries"]}
        self.assertFalse(rows[old.id]["alert"])

    # -- Salidas y permisos ---------------------------------------------------
    def test_pdf_has_no_internal_columns(self):
        """El PDF para el cliente no muestra los días sin facturar."""
        self._statement_invoice(amount=1000.0)
        self._statement_order(term=self.term_30)
        html = self.env["ir.actions.report"]._render_qweb_html(REPORT, self.customer.ids)[0]
        html = html.decode()
        self.assertIn("Entregas pendientes de facturación", html)
        self.assertIn("Comprobantes pendientes", html)
        self.assertIn("Vencimiento estimado según la condición de pago", html)
        self.assertNotIn("Días sin facturar", html)

    def test_send_action_uses_template(self):
        action = self.customer.action_account_statement_send()
        template = self.env.ref(
            "partner_account_statement.mail_template_partner_account_statement"
        )
        self.assertEqual(action["res_model"], "mail.compose.message")
        self.assertEqual(action["context"]["default_template_id"], template.id)
        self.assertEqual(action["context"]["default_res_ids"], self.customer.ids)

    def test_open_action_carries_partner(self):
        action = self.contact.action_open_account_statement()
        self.assertEqual(action["tag"], "partner_account_statement")
        self.assertEqual(action["context"]["active_id"], self.contact.id)

    def test_requires_invoicing_rights(self):
        user = new_test_user(self.env, login="sin_contabilidad", groups="base.group_user")
        with self.assertRaises(AccessError):
            self.customer.with_user(user).get_account_statement_data()
