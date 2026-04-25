from odoo import _, api, fields, models
from odoo.exceptions import UserError


class RestaurantWaitlist(models.Model):
    _name = "restaurant.waitlist"
    _description = "Restaurant Waitlist Entry"
    _order = "arrival_time asc, id asc"

    name = fields.Char(
        string="Referencia",
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: _("New"),
    )
    customer_name = fields.Char(string="Cliente", required=True)
    phone = fields.Char(string="Telefono")
    party_size = fields.Integer(string="Tamano del grupo", required=True, default=2)
    arrival_time = fields.Datetime(
        string="Hora de llegada",
        required=True,
        default=fields.Datetime.now,
    )
    quoted_wait_minutes = fields.Integer(
        string="Espera estimada (min)",
        default=15,
        help="Tiempo estimado informado al cliente.",
    )
    wait_minutes = fields.Integer(
        string="Espera actual (min)",
        compute="_compute_wait_minutes",
    )
    floor_id = fields.Many2one(
        "restaurant.floor",
        string="Area preferida",
        help="Area del restaurante preferida para este grupo.",
    )
    table_id = fields.Many2one(
        "restaurant.table",
        string="Mesa asignada",
        help="Mesa seleccionada cuando el grupo esta listo para sentarse.",
    )
    status = fields.Selection(
        [
            ("waiting", "En espera"),
            ("called", "Llamado"),
            ("seated", "Sentado"),
            ("cancelled", "Cancelado"),
            ("no_show", "No asistio"),
        ],
        string="Estado",
        required=True,
        default="waiting",
        copy=False,
    )
    seated_at = fields.Datetime(string="Hora de asignacion", readonly=True, copy=False)
    notes = fields.Text(string="Notas")
    company_id = fields.Many2one(
        "res.company",
        string="Compania",
        required=True,
        default=lambda self: self.env.company,
        readonly=True,
    )
    active = fields.Boolean(default=True)

    _party_size_positive = models.Constraint(
        "CHECK(party_size > 0)",
        "El tamano del grupo debe ser mayor que cero.",
    )
    _quoted_wait_non_negative = models.Constraint(
        "CHECK(quoted_wait_minutes >= 0)",
        "La espera estimada no puede ser negativa.",
    )

    @api.depends("arrival_time", "status", "seated_at")
    def _compute_wait_minutes(self):
        now = fields.Datetime.now()
        for entry in self:
            end_time = now
            if entry.status == "seated" and entry.seated_at:
                end_time = entry.seated_at
            if entry.arrival_time:
                delta = end_time - entry.arrival_time
                entry.wait_minutes = max(int(delta.total_seconds() // 60), 0)
            else:
                entry.wait_minutes = 0

    @api.model_create_multi
    def create(self, vals_list):
        sequence = self.env["ir.sequence"]
        for vals in vals_list:
            if not vals.get("name") or vals["name"] == _("New"):
                vals["name"] = sequence.next_by_code("restaurant.waitlist") or _("New")
            if vals.get("table_id") and not vals.get("floor_id"):
                table = self.env["restaurant.table"].browse(vals["table_id"])
                vals["floor_id"] = table.floor_id.id
        return super().create(vals_list)

    def write(self, vals):
        if vals.get("table_id") and not vals.get("floor_id"):
            table = self.env["restaurant.table"].browse(vals["table_id"])
            vals["floor_id"] = table.floor_id.id
        return super().write(vals)

    @api.onchange("table_id")
    def _onchange_table_id(self):
        if self.table_id:
            self.floor_id = self.table_id.floor_id

    @api.onchange("floor_id")
    def _onchange_floor_id(self):
        if self.table_id and self.floor_id and self.table_id.floor_id != self.floor_id:
            self.table_id = False

    def action_call_party(self):
        self.write({"status": "called"})

    def action_reset_waiting(self):
        self.write(
            {
                "status": "waiting",
                "table_id": False,
                "seated_at": False,
            }
        )

    def action_seat_party(self):
        for entry in self:
            if not entry.table_id:
                raise UserError(_("Debes asignar una mesa antes de sentar al grupo."))
        self.write(
            {
                "status": "seated",
                "seated_at": fields.Datetime.now(),
            }
        )

    def action_cancel(self):
        self.write({"status": "cancelled"})

    def action_mark_no_show(self):
        self.write({"status": "no_show"})

    def _export_for_pos(self):
        self.ensure_one()
        status_labels = dict(self._fields["status"].selection)
        return {
            "id": self.id,
            "name": self.name,
            "customer_name": self.customer_name,
            "phone": self.phone or "",
            "party_size": self.party_size,
            "arrival_time": fields.Datetime.to_string(self.arrival_time) if self.arrival_time else "",
            "quoted_wait_minutes": self.quoted_wait_minutes,
            "wait_minutes": self.wait_minutes,
            "status": self.status,
            "status_label": status_labels.get(self.status, self.status),
            "floor_id": self.floor_id.id or False,
            "floor_name": self.floor_id.name or "",
            "table_id": self.table_id.id or False,
            "table_name": str(self.table_id.table_number) if self.table_id else "",
        }

    @api.model
    def get_pos_waitlist(self):
        entries = self.search(
            [
                ("company_id", "=", self.env.company.id),
                ("status", "in", ("waiting", "called")),
            ],
            order="arrival_time asc, id asc",
        )
        return [entry._export_for_pos() for entry in entries]

    @api.model
    def create_from_pos(self, values):
        values = dict(values or {})
        vals = {
            "customer_name": (values.get("customer_name") or "").strip(),
            "phone": (values.get("phone") or "").strip(),
            "party_size": int(values.get("party_size") or 0),
            "quoted_wait_minutes": int(values.get("quoted_wait_minutes") or 0),
        }
        floor_id = values.get("floor_id")
        if floor_id:
            vals["floor_id"] = int(floor_id)
        if not vals["customer_name"]:
            raise UserError(_("Debes indicar el nombre del cliente."))
        if vals["party_size"] <= 0:
            raise UserError(_("El tamano del grupo debe ser mayor que cero."))
        if vals["quoted_wait_minutes"] < 0:
            raise UserError(_("La espera estimada no puede ser negativa."))
        entry = self.create(vals)
        return entry._export_for_pos()

    @api.model
    def action_call_party_from_pos(self, waitlist_id):
        entry = self.browse(waitlist_id).exists()
        if entry:
            entry.action_call_party()
            return entry._export_for_pos()
        return False

    @api.model
    def action_cancel_from_pos(self, waitlist_id):
        entry = self.browse(waitlist_id).exists()
        if entry:
            entry.action_cancel()
            return True
        return False

    @api.model
    def action_seat_party_from_pos(self, waitlist_id, table_id):
        entry = self.browse(waitlist_id).exists()
        if not entry:
            return False
        table = self.env["restaurant.table"].browse(table_id).exists()
        if not table:
            raise UserError(_("Debes seleccionar una mesa valida."))
        entry.write(
            {
                "table_id": table.id,
                "floor_id": table.floor_id.id,
            }
        )
        entry.action_seat_party()
        return entry._export_for_pos()
