# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    account_statement_alert_days = fields.Integer(
        string="Alerta de días sin facturar",
        default=15,
        help="En la cuenta corriente con entregas, las entregas con esta cantidad de "
        "días o más sin facturar se resaltan. Con 0 no se resalta ninguna.",
    )
