# Cuenta corriente con entregas: remitos (`partner_account_statement_stock`)

Extiende [`partner_account_statement`](../partner_account_statement/) cuando está instalado
Inventario: lo entregado pendiente de facturar se detalla por remito, con la fecha real de
entrega.

Compatible con Odoo **17.0, 18.0, 19.0 y 20.0**, **Community** y **Enterprise**.

Se instala solo cuando están `partner_account_statement` y `sale_stock`.

## Qué cambia

| Sin este módulo | Con este módulo |
|---|---|
| Una fila por línea de orden de venta | Una fila por remito y línea |
| Fecha de entrega = fecha de la orden | Fecha de entrega = validación del remito |
| Sin número de remito | Columna **Remito**, que abre el documento |

El cambio aplica a la pantalla, al PDF y al Excel. No agrega menús ni opciones.

## Reglas de cálculo

- Se toman las entregas validadas de la línea hacia el cliente.
- Las devoluciones validadas se descuentan de la entrega que les dio origen.
- Lo facturado se descuenta primero de las entregas más viejas; quedan pendientes las más
  nuevas.
- Lo entregado que no se puede asignar a un remito (por ejemplo, una cantidad entregada
  cargada a mano) queda en una fila con la fecha de la orden.

## Ramas

| Rama | Versión de Odoo | Estado |
|---|---|---|
| `17.0` | Odoo 17 Community / Enterprise | En preparación |
| `18.0` | Odoo 18 Community / Enterprise | En preparación |
| `19.0` | Odoo 19 Community / Enterprise | Disponible |
| `20.0` | Odoo 20 Community / Enterprise | En preparación |

## Tests

```bash
odoo -d test_partner_extras -i partner_account_statement_stock --test-enable \
  --test-tags /partner_account_statement_stock --stop-after-init
```

## Licencia

LGPL-3.0
