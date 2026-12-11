# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo import fields, models
from odoo.exceptions import AccessError
from odoo.tools import float_compare, format_date, formatLang

STATEMENT_ACTION = "partner_account_statement.action_partner_account_statement"
STATEMENT_TEMPLATE = "partner_account_statement.mail_template_partner_account_statement"


class ResPartner(models.Model):
    _inherit = "res.partner"

    # ------------------------------------------------------------------
    # Acciones
    # ------------------------------------------------------------------
    def action_open_account_statement(self):
        self.ensure_one()
        action = self.env["ir.actions.actions"]._for_xml_id(STATEMENT_ACTION)
        action["context"] = {
            "active_id": self.id,
            "active_ids": self.ids,
            "active_model": "res.partner",
        }
        return action

    def action_account_statement_send(self):
        self.ensure_one()
        template = self.env.ref(STATEMENT_TEMPLATE, raise_if_not_found=False)
        return {
            "type": "ir.actions.act_window",
            "res_model": "mail.compose.message",
            "view_mode": "form",
            "views": [(False, "form")],
            "target": "new",
            "context": {
                "default_model": "res.partner",
                "default_res_ids": self.ids,
                "default_template_id": template.id if template else False,
                "default_composition_mode": "comment",
            },
        }

    # ------------------------------------------------------------------
    # Datos: única fuente para la pantalla, el PDF y el Excel
    # ------------------------------------------------------------------
    def _statement_open_items_domain(self, company):
        self.ensure_one()
        return [
            ("partner_id", "child_of", self.commercial_partner_id.id),
            ("account_type", "=", "asset_receivable"),
            ("parent_state", "=", "posted"),
            ("reconciled", "=", False),
            ("company_id", "=", company.id),
        ]

    def _statement_delivery_domain(self, company):
        self.ensure_one()
        return [
            ("order_id.partner_invoice_id", "child_of", self.commercial_partner_id.id),
            ("order_id.company_id", "=", company.id),
            ("state", "=", "sale"),
            ("display_type", "=", False),
            ("is_downpayment", "=", False),
            ("qty_delivered", ">", 0),
        ]

    def _statement_format_amount(self, amount, currency):
        """Importe con el código de la moneda, para distinguir pesos de dólares."""
        number = formatLang(self.env, amount, digits=currency.decimal_places)
        return f"{currency.name} {number}"

    def _statement_estimated_due(self, order, today, amount):
        """Vencimiento estimado: hoy + plazo de pago de la orden (primer vencimiento).

        Devuelve False si la orden no tiene plazo o si el plazo es inmediato.
        """
        term = order.payment_term_id
        if not term:
            return False
        terms = term._compute_terms(
            date_ref=today,
            currency=order.currency_id,
            company=order.company_id,
            tax_amount=0.0,
            tax_amount_currency=0.0,
            sign=1,
            untaxed_amount=amount,
            untaxed_amount_currency=amount,
        )
        dates = [line["date"] for line in terms.get("line_ids", []) if line.get("date")]
        due = min(dates) if dates else False
        return due if due and due > today else False

    def _statement_open_items(self, company, today):
        """Apuntes por cobrar abiertos, agrupados por moneda."""
        rows = {}
        amls = self.env["account.move.line"].search(
            self._statement_open_items_domain(company), order="date_maturity, date, id"
        )
        for aml in amls:
            currency = aml.currency_id or company.currency_id
            residual = aml.amount_residual_currency
            if currency.is_zero(residual):
                continue
            due = aml.date_maturity or aml.date
            days = 0
            if residual < 0:
                state, due = "credit", False
            elif due < today:
                state, days = "overdue", (today - due).days
            else:
                state = "due"
            rows.setdefault(currency, []).append(
                {
                    "id": aml.id,
                    "move_id": aml.move_id.id,
                    "name": aml.move_id.name or aml.name or "",
                    "date": aml.date,
                    "due_date": due,
                    "amount": residual,
                    "state": state,
                    "days_overdue": days,
                }
            )
        return rows

    def _statement_deliveries(self, company, today):
        """Entregado sin factura publicada, agrupado por moneda."""
        rows = {}
        alert_days = company.account_statement_alert_days
        lines = self.env["sale.order.line"].search(
            self._statement_delivery_domain(company), order="order_id, sequence, id"
        )
        due_by_order = {}
        for line in lines:
            pending = line._statement_pending_qty()
            if float_compare(pending, 0.0, precision_digits=6) <= 0:
                continue
            order = line.order_id
            currency = order.currency_id
            unit_amount = line._statement_unit_amount()
            if order not in due_by_order:
                due_by_order[order] = self._statement_estimated_due(order, today, 100.0)
            for index, delivery in enumerate(line._statement_delivery_rows(pending)):
                amount = currency.round(unit_amount * delivery["qty"])
                if currency.is_zero(amount):
                    continue
                picking = delivery.get("picking")
                days = max((today - delivery["date"]).days, 0)
                rows.setdefault(currency, []).append(
                    {
                        "id": f"{line.id}-{index}",
                        "order_id": order.id,
                        "order_name": order.name,
                        "picking_id": picking.id if picking else False,
                        "picking_name": picking.name if picking else "",
                        "product": line.product_id.display_name or line.name or "",
                        "date": delivery["date"],
                        "days": days,
                        "alert": bool(alert_days and days >= alert_days),
                        "due_date": due_by_order[order],
                        "quantity": delivery["qty"],
                        "amount": amount,
                    }
                )
        for currency_rows in rows.values():
            currency_rows.sort(key=lambda row: (row["date"], row["order_name"], row["id"]))
        return rows

    def _statement_serialize_row(self, row, currency):
        """Agrega los textos ya formateados y pasa las fechas a texto."""
        values = dict(row)
        values["amount_fmt"] = self._statement_format_amount(row["amount"], currency)
        for key in ("date", "due_date"):
            value = row.get(key)
            values[f"{key}_fmt"] = format_date(self.env, value) if value else ""
            values[key] = fields.Date.to_string(value) if value else False
        return values

    def get_account_statement_data(self):
        """Cuenta corriente del contacto comercial a la fecha de hoy.

        Devuelve un bloque por moneda con los comprobantes abiertos, lo entregado
        pendiente de facturar y los totales. No convierte ni suma entre monedas.
        """
        self.ensure_one()
        user = self.env.user
        if not (
            user.has_group("account.group_account_invoice")
            or user.has_group("account.group_account_readonly")
        ):
            raise AccessError(self.env._("La cuenta corriente requiere permisos de Facturación."))
        partner = self.commercial_partner_id
        company = self.env.company
        today = fields.Date.context_today(self)

        open_items = partner._statement_open_items(company, today)
        deliveries = partner._statement_deliveries(company, today)
        currencies = self.env["res.currency"].union(*open_items, *deliveries)
        currencies = currencies.sorted(lambda c: (c != company.currency_id, c.name))

        blocks = []
        for currency in currencies:
            items = open_items.get(currency, [])
            delivered = deliveries.get(currency, [])
            invoiced = sum(row["amount"] for row in items)
            overdue = sum(row["amount"] for row in items if row["state"] == "overdue")
            to_invoice = sum(row["amount"] for row in delivered)
            totals = {
                "invoiced": invoiced,
                "overdue": overdue,
                "not_due": invoiced - overdue,
                "to_invoice": to_invoice,
                "total": invoiced + to_invoice,
            }
            blocks.append(
                {
                    "currency_id": currency.id,
                    "currency_name": currency.name,
                    "decimal_places": currency.decimal_places,
                    "open_items": [self._statement_serialize_row(r, currency) for r in items],
                    "deliveries": [self._statement_serialize_row(r, currency) for r in delivered],
                    "totals": {k: currency.round(v) for k, v in totals.items()},
                    "totals_fmt": {
                        k: self._statement_format_amount(v, currency) for k, v in totals.items()
                    },
                }
            )
        return {
            "partner_id": partner.id,
            "partner_name": partner.display_name,
            "company_name": company.name,
            "date": fields.Date.to_string(today),
            "date_fmt": format_date(self.env, today),
            "alert_days": company.account_statement_alert_days,
            "has_estimated_due": any(
                row["due_date"] for block in blocks for row in block["deliveries"]
            ),
            "has_pickings": any(
                row["picking_id"] for block in blocks for row in block["deliveries"]
            ),
            "blocks": blocks,
        }
