# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
{
    "name": "Cuenta corriente con entregas",
    "summary": "Cuenta corriente del cliente con comprobantes abiertos, entregado "
    "pendiente de facturar y totales por moneda",
    "version": "17.0.1.0.0",
    "category": "Accounting/Accounting",
    "license": "LGPL-3",
    "author": "aceleradora.la",
    "website": "https://github.com/aceleradora-la/partner-extras",
    "depends": ["account", "sale"],
    "external_dependencies": {"python": ["xlsxwriter"]},
    "data": [
        "security/ir.model.access.csv",
        "report/partner_account_statement_report.xml",
        "data/mail_template_data.xml",
        "views/partner_account_statement_views.xml",
        "views/res_partner_views.xml",
        "views/res_company_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "partner_account_statement/static/src/statement/statement.scss",
            "partner_account_statement/static/src/statement/statement.js",
            "partner_account_statement/static/src/statement/statement.xml",
        ],
    },
    "images": ["static/description/banner.png"],
    "installable": True,
    "application": False,
}
