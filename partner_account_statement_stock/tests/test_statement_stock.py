# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from datetime import timedelta

from odoo import Command, fields
from odoo.addons.partner_account_statement.tests.common import PartnerAccountStatementCommon
from odoo.tests import tagged


@tagged("post_install", "-at_install")
class TestStatementStock(PartnerAccountStatementCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.goods = cls.env["product.product"].create(
            {
                "name": "Producto con remito",
                "type": "consu",
                "is_storable": True,
                "invoice_policy": "delivery",
                "list_price": 100.0,
                "taxes_id": [Command.set(cls.tax.ids)],
            }
        )
        cls.order = cls.env["sale.order"].create(
            {
                "partner_id": cls.customer.id,
                "order_line": [
                    Command.create(
                        {
                            "product_id": cls.goods.id,
                            "product_uom_qty": 10.0,
                            "price_unit": 100.0,
                            "tax_ids": [Command.set(cls.tax.ids)],
                        }
                    )
                ],
            }
        )
        cls.order.action_confirm()
        cls.line = cls.order.order_line

    def _deliver(self, qty, days_ago=0):
        """Valida una entrega parcial y deja el resto en un remito pendiente."""
        picking = self.order.picking_ids.filtered(lambda p: p.state not in ("done", "cancel"))
        picking.ensure_one()
        picking.move_ids.quantity = qty
        picking.move_ids.picked = True
        picking.with_context(skip_backorder=True).button_validate()
        self.assertEqual(picking.state, "done")
        if days_ago:
            picking.date_done = fields.Datetime.now() - timedelta(days=days_ago)
        return picking

    def _deliveries(self):
        return self._block()["deliveries"]

    def test_one_row_per_picking(self):
        """Dos remitos de una misma orden dan dos filas, cada una con su fecha."""
        first = self._deliver(3.0, days_ago=10)
        second = self._deliver(2.0, days_ago=2)
        self.assertAlmostEqual(self.line.qty_delivered, 5.0)
        rows = self._deliveries()
        self.assertEqual([row["picking_id"] for row in rows], [first.id, second.id])
        self.assertEqual([row["quantity"] for row in rows], [3.0, 2.0])
        self.assertEqual([row["days"] for row in rows], [10, 2])
        self.assertEqual(rows[0]["picking_name"], first.name)
        self.assertTrue(self._data()["has_pickings"])
        unit = self.line.price_total / 10.0
        self.assertAlmostEqual(self._block()["totals"]["to_invoice"], unit * 5.0)

    def test_invoice_covers_oldest_delivery_first(self):
        """Lo facturado descuenta de la entrega más vieja; queda pendiente la nueva."""
        self._deliver(3.0, days_ago=10)
        self._invoice_order(self.order)
        second = self._deliver(2.0, days_ago=2)
        rows = self._deliveries()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["picking_id"], second.id)
        self.assertAlmostEqual(rows[0]["quantity"], 2.0)

    def test_fully_invoiced(self):
        self._deliver(3.0)
        self._invoice_order(self.order)
        self.assertFalse(self._deliveries())
