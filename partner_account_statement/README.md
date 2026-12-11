# Cuenta corriente con entregas (`partner_account_statement`)

Cuenta corriente del cliente que incluye lo entregado que todavía no se facturó, con los
saldos separados por moneda. Se ve en pantalla, se exporta a PDF y Excel y se envía al
cliente por correo.

Compatible con Odoo **17.0, 18.0, 19.0 y 20.0**, **Community** y **Enterprise**.

## Qué resuelve

El estándar de Odoo muestra la deuda del cliente solo con lo facturado y la totaliza en la
moneda de la compañía, aunque haya facturas en otra moneda. Este reporte muestra, por
cliente:

1. **Comprobantes abiertos**: facturas, notas de crédito y pagos a cuenta sin aplicar.
2. **Entregado pendiente de facturar**: lo entregado de cada orden de venta sin factura
   publicada.
3. **Totales por moneda**: saldo facturado, vencido, a vencer, a facturar y total. No
   convierte ni suma monedas distintas.

## Cómo se usa

- **Desde el cliente**: botón **Cuenta corriente con entregas** en la ficha del contacto.
- **Desde el menú**: Contabilidad › Reportes › Cuenta corriente con entregas, eligiendo el
  cliente.

En la pantalla:

- Cada bloque corresponde a una moneda, con su resumen arriba.
- Un clic en un comprobante abre la factura o el pago; el número de orden abre la orden de
  venta.
- **PDF** genera el estado de cuenta para el cliente.
- **Excel** descarga una hoja por moneda.
- **Enviar al cliente** abre el redactor de correo con el PDF adjunto. El envío queda en el
  historial del contacto.

El PDF también está en el menú **Imprimir** del contacto.

## Reglas de cálculo

| Tema | Regla |
|---|---|
| Alcance | Contacto comercial con sus contactos hijos, en la compañía activa |
| Fecha | Siempre a hoy. No hay fecha de corte histórica |
| Comprobantes abiertos | Apuntes por cobrar publicados y sin conciliar, en la moneda del apunte |
| Saldos a favor | Notas de crédito y pagos sin aplicar entran en negativo y restan del saldo |
| Entregado pendiente | Cantidad entregada menos cantidad facturada en facturas **publicadas** |
| Factura en borrador | Lo entregado sigue como pendiente de facturar hasta publicar la factura |
| Importe de lo entregado | Con impuestos y descuentos, en la moneda de la orden |
| Anticipos | No cuentan como entregado pendiente de facturar |
| Vencimiento estimado | Hoy + plazo de pago de la orden (primer vencimiento) |
| Plazo inmediato o sin plazo | Sin fecha estimada: se muestra como «A facturar» |
| Vencido | Solo facturas. Lo entregado sin facturar nunca cuenta como vencido |

Sin Inventario no hay remitos: la fecha de entrega es la fecha de la orden. Con Inventario
se instala solo `partner_account_statement_stock`, que usa la fecha de cada remito.

## Qué ve el cliente y qué no

La pantalla interna muestra los **días sin facturar** de cada entrega. El PDF y el correo
al cliente no los incluyen. Cuando hay vencimientos estimados, el PDF aclara al pie que la
fecha definitiva surge de la factura.

## Configuración

Ajustes › Compañías › la compañía › Información general › **Cuenta corriente con entregas**:

| Opción | Valor inicial | Efecto |
|---|---|---|
| Alerta de días sin facturar | 15 | Resalta las entregas con esa cantidad de días o más. Con 0 no resalta ninguna |

El texto del correo se edita en Ajustes › Técnico › Plantillas de correo, plantilla
**Cuenta corriente con entregas: envío al cliente**.

## Permisos

Lo usan los grupos de Facturación y de solo lectura de Contabilidad. Un usuario sin esos
permisos no ve el botón ni el menú.

## Instalación

Requiere `account`, `sale` y la librería Python `xlsxwriter` (incluida en Odoo.sh y en la
imagen oficial de Odoo).

```bash
git clone -b 19.0 https://github.com/aceleradora-la/partner-extras.git
```

Agregar la carpeta al `addons_path`, actualizar la lista de aplicaciones e instalar
**Cuenta corriente con entregas**.

## Ramas

| Rama | Versión de Odoo | Estado |
|---|---|---|
| `17.0` | Odoo 17 Community / Enterprise | En preparación |
| `18.0` | Odoo 18 Community / Enterprise | En preparación |
| `19.0` | Odoo 19 Community / Enterprise | Disponible |
| `20.0` | Odoo 20 Community / Enterprise | En preparación |

## Tests

```bash
odoo -d test_partner_extras -i partner_account_statement --test-enable \
  --test-tags /partner_account_statement --stop-after-init
```

## Licencia

LGPL-3.0
