# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from datetime import timedelta

from odoo import Command, fields
from odoo.addons.account.tests.common import AccountTestInvoicingCommon


class PartnerAccountStatementCommon(AccountTestInvoicingCommon):
    @classmethod
    def get_default_groups(cls):
        # El usuario de prueba de contabilidad no puede crear órdenes de venta.
        return super().get_default_groups() | cls.quick_ref("sales_team.group_sale_manager")

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company_data_2 = cls.setup_other_company()
        cls.company = cls.company_data["company"]
        cls.today = fields.Date.context_today(cls.env.user)
        cls.foreign_currency = cls.setup_other_currency("EUR")
        cls.foreign_pricelist = cls.env["product.pricelist"].create(
            {"name": "Lista EUR", "currency_id": cls.foreign_currency.id}
        )
        cls.customer = cls.env["res.partner"].create({"name": "Cliente SA", "is_company": True})
        cls.contact = cls.env["res.partner"].create(
            {"name": "Sucursal", "parent_id": cls.customer.id, "type": "invoice"}
        )
        cls.tax = cls.company_data["default_tax_sale"]
        cls.service = cls.env["product.product"].create(
            {
                "name": "Servicio entregado",
                "type": "service",
                "invoice_policy": "delivery",
                "list_price": 100.0,
                "taxes_id": [Command.set(cls.tax.ids)],
            }
        )
        cls.term_30 = cls.env["account.payment.term"].create(
            {
                "name": "30 días",
                "line_ids": [
                    Command.create({"value": "percent", "value_amount": 100.0, "nb_days": 30})
                ],
            }
        )
        cls.term_immediate = cls.env.ref("account.account_payment_term_immediate")

    @classmethod
    def _statement_order(cls, delivered=4.0, qty=10.0, partner=None, term=None, pricelist=None):
        """Orden confirmada con una línea de servicio y cantidad entregada manual."""
        values = {
            "partner_id": (partner or cls.customer).id,
            "payment_term_id": term.id if term else False,
            "order_line": [
                Command.create(
                    {
                        "product_id": cls.service.id,
                        "product_uom_qty": qty,
                        "price_unit": 100.0,
                        "tax_ids": [Command.set(cls.tax.ids)],
                    }
                )
            ],
        }
        if pricelist:
            values["pricelist_id"] = pricelist.id
        order = cls.env["sale.order"].create(values)
        order.order_line.price_unit = 100.0
        order.action_confirm()
        if delivered:
            order.order_line.qty_delivered = delivered
        return order

    @classmethod
    def _invoice_order(cls, order, post=True):
        invoice = order._create_invoices()
        if post:
            invoice.action_post()
        return invoice

    @classmethod
    def _statement_invoice(
        cls,
        amount=1000.0,
        days_ago=0,
        term=None,
        currency=None,
        partner=None,
        company=None,
        move_type="out_invoice",
    ):
        """Comprobante publicado de una línea sin impuestos."""
        company = company or cls.company
        invoice = (
            cls.env["account.move"]
            .with_company(company)
            .create(
                {
                    "move_type": move_type,
                    "partner_id": (partner or cls.customer).id,
                    "invoice_date": cls.today - timedelta(days=days_ago),
                    "currency_id": (currency or company.currency_id).id,
                    "invoice_payment_term_id": (term or cls.term_immediate).id,
                    "invoice_line_ids": [
                        Command.create(
                            {
                                "name": "Línea de prueba",
                                "quantity": 1.0,
                                "price_unit": amount,
                                "tax_ids": [Command.clear()],
                            }
                        )
                    ],
                }
            )
        )
        invoice.action_post()
        return invoice

    def _data(self, partner=None):
        return (partner or self.customer).get_account_statement_data()

    def _block(self, currency=None, partner=None):
        currency = currency or self.company.currency_id
        blocks = [b for b in self._data(partner)["blocks"] if b["currency_id"] == currency.id]
        self.assertEqual(len(blocks), 1, "Se esperaba un bloque para la moneda")
        return blocks[0]
