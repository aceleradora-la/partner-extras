/** @odoo-module **/

import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

const REPORT_NAME = "partner_account_statement.report_partner_account_statement";

/**
 * Cuenta corriente con entregas: comprobantes abiertos y entregado pendiente de
 * facturar de un cliente, con totales por moneda. Los datos, ya formateados, salen
 * de res.partner.get_account_statement_data(), la misma fuente del PDF y el Excel.
 */
export class PartnerAccountStatement extends Component {
    static template = "partner_account_statement.Statement";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        const action = this.props.action || {};
        const context = action.context || {};
        const params = action.params || {};
        this.partnerId = params.partner_id || context.active_id || null;
        this.state = useState({ data: null, loading: true, error: null });
        onWillStart(() => this.load());
    }

    async load() {
        this.state.loading = true;
        this.state.error = null;
        if (!this.partnerId) {
            this.state.error = "no_partner";
            this.state.loading = false;
            return;
        }
        try {
            this.state.data = await this.orm.call("res.partner", "get_account_statement_data", [
                [this.partnerId],
            ]);
        } catch (error) {
            this.state.error = (error && error.data && error.data.message) || String(error);
        } finally {
            this.state.loading = false;
        }
    }

    get blocks() {
        return this.state.data ? this.state.data.blocks : [];
    }

    openRecord(model, id) {
        if (!id) {
            return;
        }
        return this.action.doAction({
            type: "ir.actions.act_window",
            res_model: model,
            res_id: id,
            views: [[false, "form"]],
            target: "current",
        });
    }

    openPartner() {
        return this.openRecord("res.partner", this.state.data.partner_id);
    }

    printPdf() {
        return this.action.doAction({
            type: "ir.actions.report",
            report_type: "qweb-pdf",
            report_name: REPORT_NAME,
            report_file: REPORT_NAME,
            context: { active_ids: [this.partnerId], active_model: "res.partner" },
        });
    }

    exportXlsx() {
        window.location = `/partner_account_statement/xlsx/${this.partnerId}`;
    }

    async sendToCustomer() {
        const action = await this.orm.call("res.partner", "action_account_statement_send", [
            [this.partnerId],
        ]);
        return this.action.doAction(action);
    }
}

registry.category("actions").add("partner_account_statement", PartnerAccountStatement);
