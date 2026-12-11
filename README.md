# partner-extras

Módulos extra de Odoo para clientes y proveedores.

Compatible con Odoo **Community** y **Enterprise**. Cada versión de Odoo tiene
su propia rama: `17.0`, `18.0` y `19.0`.

## Módulos

| Módulo | Descripción |
|--------|-------------|
| [`partner_fantasy_name`](partner_fantasy_name/) | Nombre de Fantasía en clientes/proveedores, buscable en pedidos de venta, facturas y disponible en las tablas dinámicas de los reportes de ventas y facturación. |
| [`partner_fantasy_name_l10n_ar`](partner_fantasy_name_l10n_ar/) | Imprime el Nombre de Fantasía y (opcionalmente) la Dirección de Entrega en la factura argentina (`l10n_ar`), configurable por compañía. Se auto-instala si están `partner_fantasy_name` y `l10n_ar`. |
| [`partner_account_statement`](partner_account_statement/) | Cuenta corriente del cliente con comprobantes abiertos, entregado pendiente de facturar y totales por moneda. Pantalla, PDF, Excel y envío por correo. Disponible en `17.0`, `18.0` y `19.0`. |
| [`partner_account_statement_stock`](partner_account_statement_stock/) | Detalla lo entregado pendiente de facturar por remito, con la fecha real de entrega. Se auto-instala si están `partner_account_statement` y `sale_stock`. Disponible en `17.0`, `18.0` y `19.0`. |

## Instalación

```bash
git clone -b 18.0 https://github.com/aceleradora-la/partner-extras.git
```

(reemplazar `18.0` por la rama correspondiente a su versión de Odoo)

Agregar la carpeta al `addons_path` de Odoo, actualizar la lista de
aplicaciones e instalar el módulo deseado.
