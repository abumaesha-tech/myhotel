from odoo import api, fields, models
from odoo.exceptions import ValidationError


class HotelRatePlan(models.Model):
    _name = 'hotel.rate.plan'
    _description = 'Hotel Rate Plan / Package'
    _order = 'sequence, name'

    name = fields.Char(string='Rate Plan Name', required=True)
    code = fields.Char(string='Code', required=True)
    sequence = fields.Integer(default=10)
    plan_type = fields.Selection([
        ('rack', 'Rack Rate'),
        ('seasonal', 'High Season / Seasonal'),
        ('long_stay', 'Long Stay'),
        ('corp_ta', 'Corporate / Travel Agent'),
        ('promo', 'Promotion'),
    ], string='Plan Type', default='rack', required=True)
    meal_plan = fields.Selection([
        ('ro', 'Room Only (RO)'),
        ('bb', 'Bed & Breakfast (BB)'),
        ('hb', 'Half Board (HB)'),
        ('fb', 'Full Board (FB)'),
    ], string='Meal Plan', default='ro', required=True)
    tax_ids = fields.Many2many(
        'account.tax',
        string='Included Taxes',
        domain=[('type_tax_use', '=', 'sale')],
        help='Tax & Service Charge (configured as Included in Price / Net).',
    )
    is_default = fields.Boolean(string='Default Rate Plan')
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ('code_uniq', 'unique(code)', 'Rate Plan code must be unique!'),
    ]


class HotelTariff(models.Model):
    _name = 'hotel.tariff'
    _description = 'Hotel Tariff Chart'
    _order = 'room_type_id, rate_plan_id, date_from desc'

    name = fields.Char(string='Description', compute='_compute_name', store=True)
    rate_plan_id = fields.Many2one('hotel.rate.plan', string='Rate Plan', required=True, ondelete='cascade')
    room_type_id = fields.Many2one('hotel.room.type', string='Room Type', required=True, ondelete='cascade')
    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        default=lambda self: self.env.company.currency_id,
        required=True,
    )
    date_from = fields.Date(string='Valid From')
    date_to = fields.Date(string='Valid To')

    rack_rate = fields.Monetary(string='Rack Rate', currency_field='currency_id')
    rate_single = fields.Monetary(string='Single (1 Adult)', currency_field='currency_id', required=True)
    rate_double = fields.Monetary(string='Double (2 Adults)', currency_field='currency_id')
    rate_triple = fields.Monetary(string='Triple (3 Adults)', currency_field='currency_id')
    rate_four = fields.Monetary(string='Four (4 Adults)', currency_field='currency_id')
    rate_five = fields.Monetary(string='Five (5 Adults)', currency_field='currency_id')
    rate_six = fields.Monetary(string='Six (6 Adults)', currency_field='currency_id')
    child_charge = fields.Monetary(string='Extra Child / Night', currency_field='currency_id', default=0.0)
    extra_bed_charge = fields.Monetary(string='Extra Bed / Night', currency_field='currency_id', default=0.0)
    active = fields.Boolean(default=True)

    @api.depends('room_type_id', 'rate_plan_id', 'date_from', 'date_to')
    def _compute_name(self):
        for rec in self:
            rt = rec.room_type_id.name or ''
            rp = rec.rate_plan_id.name or ''
            if rec.date_from and rec.date_to:
                rec.name = f"{rt} - {rp} ({rec.date_from} s/d {rec.date_to})"
            else:
                rec.name = f"{rt} - {rp}"

    @api.constrains('date_from', 'date_to')
    def _check_dates(self):
        for rec in self:
            if rec.date_from and rec.date_to and rec.date_to < rec.date_from:
                raise ValidationError('Valid To date must be after Valid From date.')

    def get_nightly_rate(self, adults=1, children=0, extra_beds=0):
        """Return net nightly rate based on occupancy and extra bed."""
        self.ensure_one()
        occ_map = {
            1: self.rate_single,
            2: self.rate_double or self.rate_single,
            3: self.rate_triple or self.rate_double or self.rate_single,
            4: self.rate_four or self.rate_triple or self.rate_double or self.rate_single,
            5: self.rate_five or self.rate_four or self.rate_triple or self.rate_double or self.rate_single,
            6: self.rate_six or self.rate_five or self.rate_four or self.rate_triple or self.rate_double or self.rate_single,
        }
        base = occ_map.get(min(max(adults, 1), 6), self.rate_single)
        return base + (max(children, 0) * self.child_charge) + (max(extra_beds, 0) * self.extra_bed_charge)
