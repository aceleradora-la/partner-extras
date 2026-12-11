# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
from odoo import fields, models


class PartnerAccountStatementWizard(models.TransientModel):
    _name = "partner.account.statement.wizard"
    _description = "Selección de cliente para la cuenta corriente con entregas"

    partner_id = fields.Many2one("res.partner", string="Cliente", required=True)

    def action_open(self):
        self.ensure_one()
        return self.partner_id.action_open_account_statement()
