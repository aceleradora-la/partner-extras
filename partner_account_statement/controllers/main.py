# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
import io
import re

import xlsxwriter
from werkzeug.exceptions import NotFound

from odoo import http
from odoo.http import content_disposition, request

XLSX_MIMETYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


class PartnerAccountStatementController(http.Controller):
    @http.route("/partner_account_statement/xlsx/<int:partner_id>", type="http", auth="user")
    def export_xlsx(self, partner_id, **kwargs):
        partner = request.env["res.partner"].browse(partner_id).exists()
        if not partner:
            raise NotFound()
        # Misma fuente de datos que la pantalla y el PDF; valida los permisos.
        data = partner.get_account_statement_data()
        _ = request.env._

        buffer = io.BytesIO()
        workbook = xlsxwriter.Workbook(buffer, {"in_memory": True})
        title = workbook.add_format({"bold": True, "font_size": 14})
        bold = workbook.add_format({"bold": True})
        head = workbook.add_format({"bold": True, "bottom": 1})
        head_right = workbook.add_format({"bold": True, "bottom": 1, "align": "right"})
        total_label = workbook.add_format({"bold": True, "top": 1})

        for block in data["blocks"] or [{}]:
            currency = block.get("currency_name") or _("Sin movimientos")
            decimals = "0" * block.get("decimal_places", 2)
            number = workbook.add_format({"num_format": f"#,##0.{decimals}"})
            total = workbook.add_format(
                {"num_format": f"#,##0.{decimals}", "bold": True, "top": 1}
            )
            sheet = workbook.add_worksheet(currency[:31])
            sheet.set_column(0, 0, 14)
            sheet.set_column(1, 1, 34)
            sheet.set_column(2, 4, 18)
            sheet.set_column(5, 6, 16)

            sheet.write(0, 0, _("Cuenta corriente con entregas"), title)
            sheet.write(1, 0, data["partner_name"], bold)
            sheet.write(
                2, 0, _("Al %(date)s · %(currency)s", date=data["date_fmt"], currency=currency)
            )
            row = 4
            if not block:
                sheet.write(row, 0, _("El cliente no tiene saldos ni entregas pendientes."))
                continue

            sheet.write(row, 0, _("Comprobantes abiertos"), bold)
            row += 1
            for col, label in enumerate(
                (_("Fecha"), _("Comprobante"), _("Vencimiento"), _("Estado"))
            ):
                sheet.write(row, col, label, head)
            sheet.write(row, 4, _("Saldo"), head_right)
            row += 1
            states = {
                "overdue": _("Vencida"),
                "due": _("A vencer"),
                "credit": _("A favor del cliente"),
            }
            for item in block["open_items"]:
                sheet.write(row, 0, item["date_fmt"])
                sheet.write(row, 1, item["name"])
                sheet.write(row, 2, item["due_date_fmt"])
                sheet.write(row, 3, states[item["state"]])
                sheet.write_number(row, 4, item["amount"], number)
                row += 1
            sheet.write(row, 0, _("Saldo facturado"), total_label)
            for col in range(1, 4):
                sheet.write_blank(row, col, None, total_label)
            sheet.write_number(row, 4, block["totals"]["invoiced"], total)
            row += 2

            sheet.write(row, 0, _("Entregado pendiente de facturar"), bold)
            row += 1
            labels = (
                _("Entrega"),
                _("Producto"),
                _("Orden"),
                _("Remito"),
                _("Venc. estimado"),
                _("Días sin facturar"),
            )
            for col, label in enumerate(labels):
                sheet.write(row, col, label, head)
            sheet.write(row, 6, _("Importe con impuestos"), head_right)
            row += 1
            for delivery in block["deliveries"]:
                sheet.write(row, 0, delivery["date_fmt"])
                sheet.write(row, 1, delivery["product"])
                sheet.write(row, 2, delivery["order_name"])
                sheet.write(row, 3, delivery["picking_name"])
                sheet.write(row, 4, delivery["due_date_fmt"])
                sheet.write_number(row, 5, delivery["days"])
                sheet.write_number(row, 6, delivery["amount"], number)
                row += 1
            sheet.write(row, 0, _("Pendiente de facturar"), total_label)
            for col in range(1, 6):
                sheet.write_blank(row, col, None, total_label)
            sheet.write_number(row, 6, block["totals"]["to_invoice"], total)
            row += 2

            sheet.write(row, 0, _("Resumen"), bold)
            row += 1
            summary = (
                ("overdue", _("Vencido")),
                ("not_due", _("A vencer")),
                ("to_invoice", _("A facturar")),
                ("total", _("Total")),
            )
            for key, label in summary:
                sheet.write(row, 0, label, bold if key == "total" else None)
                sheet.write_number(
                    row, 1, block["totals"][key], total if key == "total" else number
                )
                row += 1

        workbook.close()
        safe_name = re.sub(r"[^\w\- ]+", "", data["partner_name"]).strip() or "cliente"
        filename = f"Cuenta corriente - {safe_name}.xlsx"
        return request.make_response(
            buffer.getvalue(),
            headers=[
                ("Content-Type", XLSX_MIMETYPE),
                ("Content-Disposition", content_disposition(filename)),
            ],
        )
