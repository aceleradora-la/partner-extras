# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo import fields, models


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    def _statement_invoiced_posted_qty(self):
        """Cantidad facturada en facturas publicadas, en la unidad de la línea.

        No se usa ``qty_invoiced`` porque cuenta también las facturas en borrador: lo
        entregado con factura en borrador no figura como deuda y tampoco figuraría como
        pendiente de facturar.
        """
        self.ensure_one()
        qty = 0.0
        for invoice_line in self.invoice_lines:
            move = invoice_line.move_id
            if move.state != "posted":
                continue
            invoice_qty = invoice_line.product_uom_id._compute_quantity(
                invoice_line.quantity, self.product_uom_id, round=False
            )
            if move.move_type == "out_invoice":
                qty += invoice_qty
            elif move.move_type == "out_refund":
                qty -= invoice_qty
        return qty

    def _statement_pending_qty(self):
        """Cantidad entregada que todavía no tiene factura publicada."""
        self.ensure_one()
        return self.qty_delivered - self._statement_invoiced_posted_qty()

    def _statement_unit_amount(self):
        """Importe por unidad con impuestos y descuentos, en la moneda de la orden."""
        self.ensure_one()
        if self.product_uom_qty:
            return self.price_total / self.product_uom_qty
        return self.price_unit * (1 - (self.discount or 0.0) / 100.0)

    def _statement_delivery_rows(self, pending_qty):
        """Reparte la cantidad pendiente en entregas.

        Devuelve una lista de dicts ``{"date", "qty", "picking"}``. Sin Inventario no
        hay remitos: una sola fila con la fecha de la orden como aproximación.
        ``partner_account_statement_stock`` lo reemplaza por una fila por remito.
        """
        self.ensure_one()
        order_date = fields.Datetime.context_timestamp(self, self.order_id.date_order)
        return [{"date": order_date.date(), "qty": pending_qty, "picking": False}]
