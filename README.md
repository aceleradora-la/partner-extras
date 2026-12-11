# partner-extras

Módulos extra de Odoo para clientes y proveedores.

Compatible con Odoo **Community** y **Enterprise**. Cada versión de Odoo tiene
su propia rama: `17.0`, `18.0`, `19.0` y `20.0`.

Esta rama (`20.0`) todavía no incluye `partner_fantasy_name` ni
`partner_fantasy_name_l10n_ar`, que están en `17.0`, `18.0` y `19.0`.

## Módulos

| Módulo | Descripción |
|--------|-------------|
| [`partner_account_statement`](partner_account_statement/) | Cuenta corriente del cliente con comprobantes abiertos, entregado pendiente de facturar y totales por moneda. Pantalla, PDF, Excel y envío por correo. |
| [`partner_account_statement_stock`](partner_account_statement_stock/) | Detalla lo entregado pendiente de facturar por remito, con la fecha real de entrega. Se auto-instala si están `partner_account_statement` y `sale_stock`. |

## Instalación

```bash
git clone -b 20.0 https://github.com/aceleradora-la/partner-extras.git
```

(reemplazar `20.0` por la rama correspondiente a su versión de Odoo)

Agregar la carpeta al `addons_path` de Odoo, actualizar la lista de
aplicaciones e instalar el módulo deseado.
