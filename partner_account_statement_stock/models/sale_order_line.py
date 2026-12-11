# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo import fields, models
from odoo.tools import float_compare


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    def _statement_delivered_moves(self):
        """Entregas validadas de la línea: lista de ``(remito, fecha, cantidad neta)``.

        La cantidad va en la unidad de la línea y descuenta las devoluciones validadas
        de cada entrega. Ordenadas de la más nueva a la más vieja.
        """
        self.ensure_one()
        result = []
        moves = self.move_ids.filtered(
            lambda m: m.state == "done" and m.location_dest_id.usage == "customer"
        )
        for move in moves:
            returned = sum(
                returned_move.product_uom._compute_quantity(
                    returned_move.quantity, self.product_uom_id, round=False
                )
                for returned_move in move.returned_move_ids
                if returned_move.state == "done"
            )
            qty = move.product_uom._compute_quantity(
                move.quantity, self.product_uom_id, round=False
            )
            net = qty - returned
            if float_compare(net, 0.0, precision_digits=6) <= 0:
                continue
            done = move.picking_id.date_done or move.date
            date = fields.Datetime.context_timestamp(self, done).date()
            result.append((move.picking_id, date, net))
        result.sort(key=lambda item: (item[1], item[0].id), reverse=True)
        return result

    def _statement_delivery_rows(self, pending_qty):
        """Una fila por remito con la fecha real de entrega.

        Se asume que la facturación cubre primero las entregas más viejas, así que lo
        pendiente se asigna a las más nuevas. Lo que no se puede asignar a un remito
        (cantidad entregada cargada a mano, kits) queda con la fecha de la orden.
        """
        self.ensure_one()
        rows = []
        remaining = pending_qty
        for picking, date, qty in self._statement_delivered_moves():
            if float_compare(remaining, 0.0, precision_digits=6) <= 0:
                break
            assigned = min(qty, remaining)
            remaining -= assigned
            for row in rows:
                if row["picking"] == picking:
                    row["qty"] += assigned
                    break
            else:
                rows.append({"date": date, "qty": assigned, "picking": picking})
        if float_compare(remaining, 0.0, precision_digits=6) > 0:
            rows.extend(super()._statement_delivery_rows(remaining))
        return rows
