/** @odoo-module */

import { _t } from "@web/core/l10n/translation";
import { useService } from "@web/core/utils/hooks";
import { Component, onWillStart, useState } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";
import { usePos } from "@point_of_sale/app/hooks/pos_hook";

export class WaitlistPopup extends Component {
    static template = "pos_restaurant_waitlist.WaitlistPopup";
    static components = { Dialog };
    static props = {
        close: Function,
    };

    setup() {
        this.pos = usePos();
        this.orm = useService("orm");
        this.notification = useService("notification");
        this.state = useState({
            loading: true,
            entries: [],
            assignments: {},
            form: this.getDefaultForm(),
        });

        onWillStart(async () => {
            await this.loadEntries();
        });
    }

    getDefaultForm() {
        return {
            customer_name: "",
            phone: "",
            party_size: 2,
            quoted_wait_minutes: 15,
            floor_id: this.pos.currentFloor?.id || false,
        };
    }

    get floors() {
        return this.pos.models["restaurant.floor"].filter((floor) => floor.active !== false);
    }

    get tables() {
        return this.pos.models["restaurant.table"].filter((table) => table.active !== false);
    }

    normalizeId(value) {
        const numericValue = parseInt(value, 10);
        return Number.isNaN(numericValue) ? false : numericValue;
    }

    getTableById(tableId) {
        return this.tables.find((table) => table.id === tableId);
    }

    getTablesForEntry(entry) {
        return this.tables.filter(
            (table) => !entry.floor_id || table.floor_id?.id === entry.floor_id
        );
    }

    getTableLabel(table) {
        const floorName = table.floor_id?.name ? `${table.floor_id.name} / ` : "";
        return `${floorName}Mesa ${table.table_number}`;
    }

    getStatusClass(entry) {
        const classByStatus = {
            waiting: "text-bg-info",
            called: "text-bg-warning",
            seated: "text-bg-success",
            cancelled: "text-bg-secondary",
            no_show: "text-bg-secondary",
        };
        return classByStatus[entry.status] || "text-bg-secondary";
    }

    async loadEntries() {
        this.state.loading = true;
        try {
            const entries = await this.orm.call("restaurant.waitlist", "get_pos_waitlist", []);
            this.state.entries = entries;
            this.state.assignments = Object.fromEntries(
                entries.map((entry) => [entry.id, entry.table_id || false])
            );
        } finally {
            this.state.loading = false;
        }
    }

    resetForm() {
        Object.assign(this.state.form, this.getDefaultForm());
    }

    async createEntry() {
        const customerName = (this.state.form.customer_name || "").trim();
        if (!customerName) {
            this.notification.add(_t("Debes ingresar el nombre del cliente."), {
                type: "warning",
            });
            return;
        }

        const payload = {
            customer_name: customerName,
            phone: this.state.form.phone || "",
            party_size: parseInt(this.state.form.party_size, 10) || 0,
            quoted_wait_minutes: parseInt(this.state.form.quoted_wait_minutes, 10) || 0,
            floor_id: this.state.form.floor_id || false,
        };

        await this.orm.call("restaurant.waitlist", "create_from_pos", [payload]);
        this.notification.add(_t("Turno agregado a la lista de espera."), {
            type: "success",
        });
        this.resetForm();
        await this.loadEntries();
    }

    async callEntry(entry) {
        await this.orm.call("restaurant.waitlist", "action_call_party_from_pos", [entry.id]);
        this.notification.add(_t("Grupo marcado como llamado."), {
            type: "success",
        });
        await this.loadEntries();
    }

    async cancelEntry(entry) {
        await this.orm.call("restaurant.waitlist", "action_cancel_from_pos", [entry.id]);
        this.notification.add(_t("Turno cancelado."), {
            type: "success",
        });
        await this.loadEntries();
    }

    async seatEntry(entry) {
        const tableId = this.state.assignments[entry.id];
        if (!tableId) {
            this.notification.add(_t("Asigna una mesa antes de sentar al grupo."), {
                type: "warning",
            });
            return;
        }

        await this.orm.call("restaurant.waitlist", "action_seat_party_from_pos", [
            entry.id,
            tableId,
        ]);
        const table = this.getTableById(tableId);
        this.notification.add(_t("Grupo sentado correctamente."), {
            type: "success",
        });
        await this.loadEntries();

        if (table) {
            await this.pos.setTable(table);
            this.pos.navigate("ProductScreen");
            this.props.close();
        }
    }

    onCreateFloorChange(ev) {
        this.state.form.floor_id = this.normalizeId(ev.target.value);
    }

    onTableAssignmentChange(entry, ev) {
        this.state.assignments[entry.id] = this.normalizeId(ev.target.value);
    }
}
