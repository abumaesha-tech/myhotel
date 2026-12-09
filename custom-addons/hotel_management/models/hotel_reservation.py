from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class HotelReservation(models.Model):
    _name = 'hotel.reservation'
    _description = 'Hotel Reservation'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'check_in_date desc, id desc'

    name = fields.Char(string='Res ID', required=True, copy=False, readonly=True, default='New')
    group_ref = fields.Char(string='Group ID', tracking=True)
    third_party_res_id = fields.Char(string='3rd Party / OTA Ref#', tracking=True)
    booking_type = fields.Selection([
        ('individual', 'Individual'),
        ('group', 'Group'),
        ('travel_agent', 'Travel Agent / OTA'),
        ('house_use', 'House Use'),
        ('complimentary', 'Complimentary'),
    ], string='Booking Type', default='individual', required=True, tracking=True)

    guest_id = fields.Many2one('res.partner', string='Guest Name', required=True, tracking=True)
    guest_phone = fields.Char(related='guest_id.phone', string='Phone', readonly=False)
    guest_email = fields.Char(related='guest_id.email', string='Email', readonly=False)
    travel_agent_id = fields.Many2one(
        'res.partner',
        string='Travel Agent / OTA / Corp',
        domain=[('is_travel_agent', '=', True)],
        tracking=True,
    )
    sharer_ids = fields.Many2many(
        'res.partner',
        'hotel_reservation_sharer_rel',
        'reservation_id',
        'partner_id',
        string='Room Sharers',
    )

    source = fields.Selection([
        ('walk_in', 'Walk-In'),
        ('phone', 'Phone'),
        ('website', 'Direct Website'),
        ('agoda', 'Agoda'),
        ('traveloka', 'Traveloka'),
        ('tiket', 'Tiket.com'),
        ('ctrip', 'Ctrip / Trip.com'),
        ('booking_com', 'Booking.com'),
        ('corporate', 'Corporate'),
        ('other', 'Other'),
    ], string='Source', default='walk_in', required=True, tracking=True)
    sub_source = fields.Char(string='Sub-Source')
    market_segment = fields.Char(string='Market Segment')
    sales_person_id = fields.Many2one('res.users', string='Sales Person', default=lambda self: self.env.user)

    check_in_date = fields.Date(string='Check-In Date', required=True, default=fields.Date.context_today, tracking=True)
    check_out_date = fields.Date(string='Check-Out Date', required=True, tracking=True)
    nights = fields.Integer(string='Nights', compute='_compute_nights', store=True)
    actual_check_in = fields.Datetime(string='Actual Check-In', readonly=True)
    actual_check_out = fields.Datetime(string='Actual Check-Out', readonly=True)

    room_type_id = fields.Many2one('hotel.room.type', string='Room Type', required=True, tracking=True)
    room_id = fields.Many2one(
        'hotel.room',
        string='Room#',
        domain="[('room_type_id', '=', room_type_id)]",
        tracking=True,
    )
    floor = fields.Char(related='room_id.floor', string='Floor', store=True)
    block = fields.Char(related='room_id.block', string='Block', store=True)

    adults = fields.Integer(string='Adults', default=1, required=True)
    children = fields.Integer(string='Children', default=0)
    extra_beds = fields.Integer(string='Extra Beds', default=0)

    rate_plan_id = fields.Many2one('hotel.rate.plan', string='Rate Plan', tracking=True)
    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        default=lambda self: self.env.company.currency_id,
        required=True,
    )
    rack_rate = fields.Monetary(string='Rack Rate', currency_field='currency_id')
    rate_per_night = fields.Monetary(string='Rate / Night (Net)', currency_field='currency_id', tracking=True)
    discount_amount = fields.Monetary(string='Discount', currency_field='currency_id', default=0.0)
    total_amount = fields.Monetary(
        string='Total Amount (Net)',
        currency_field='currency_id',
        compute='_compute_total_amount',
        store=True,
    )

    pay_terms = fields.Selection([
        ('guest', 'Collect from Guest'),
        ('city_ledger', 'City Ledger (Travel Agent / Corp)'),
    ], string='Pay Terms', default='guest', required=True, tracking=True)

    arrival_mode = fields.Char(string='Arrival Mode')
    flight_number = fields.Char(string='Arrival / Flight#')
    arrival_time = fields.Char(string='Arrival Time')
    preferences = fields.Text(string='Guest Preferences')
    notes = fields.Text(string='Internal Notes')

    state = fields.Selection([
        ('draft', 'Draft'),
        ('temp', 'Temp Reserve'),
        ('reserved', 'Reserved'),
        ('checked_in', 'Checked In'),
        ('checked_out', 'Checked Out'),
        ('no_show', 'No Show'),
        ('cancelled', 'Cancelled'),
    ], string='Status', default='draft', required=True, tracking=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('hotel.reservation') or 'New'
        return super().create(vals_list)

    @api.depends('check_in_date', 'check_out_date')
    def _compute_nights(self):
        for rec in self:
            if rec.check_in_date and rec.check_out_date:
                delta = (rec.check_out_date - rec.check_in_date).days
                rec.nights = max(delta, 0)
            else:
                rec.nights = 0

    @api.depends('nights', 'rate_per_night', 'discount_amount', 'booking_type')
    def _compute_total_amount(self):
        for rec in self:
            if rec.booking_type in ('house_use', 'complimentary'):
                rec.total_amount = 0.0
            else:
                gross = rec.nights * rec.rate_per_night
                rec.total_amount = max(gross - rec.discount_amount, 0.0)

    @api.onchange('room_type_id', 'rate_plan_id', 'check_in_date', 'adults', 'children', 'extra_beds')
    def _onchange_tariff_lookup(self):
        for rec in self:
            if not rec.room_type_id or not rec.rate_plan_id:
                continue
            domain = [
                ('room_type_id', '=', rec.room_type_id.id),
                ('rate_plan_id', '=', rec.rate_plan_id.id),
            ]
            tariffs = self.env['hotel.tariff'].search(domain)
            matched = False
            for t in tariffs:
                if rec.check_in_date:
                    if t.date_from and rec.check_in_date < t.date_from:
                        continue
                    if t.date_to and rec.check_in_date > t.date_to:
                        continue
                matched = t
                break
            if matched:
                rec.rack_rate = matched.rack_rate
                rec.rate_per_night = matched.get_nightly_rate(rec.adults, rec.children, rec.extra_beds)

    @api.onchange('travel_agent_id')
    def _onchange_travel_agent_id(self):
        if self.travel_agent_id:
            self.booking_type = 'travel_agent'
            if self.travel_agent_id.credit_allowed:
                self.pay_terms = 'city_ledger'

    @api.constrains('check_in_date', 'check_out_date')
    def _check_dates(self):
        for rec in self:
            if rec.check_in_date and rec.check_out_date and rec.check_out_date <= rec.check_in_date:
                raise ValidationError('Check-Out Date must be strictly after Check-In Date.')

    @api.constrains('room_id', 'check_in_date', 'check_out_date', 'state')
    def _check_room_overlap(self):
        active_states = ('temp', 'reserved', 'checked_in')
        for rec in self:
            if not rec.room_id or rec.state not in active_states:
                continue
            overlapping = self.search([
                ('id', '!=', rec.id),
                ('room_id', '=', rec.room_id.id),
                ('state', 'in', active_states),
                ('check_in_date', '<', rec.check_out_date),
                ('check_out_date', '>', rec.check_in_date),
            ], limit=1)
            if overlapping:
                raise ValidationError(
                    f"Room {rec.room_id.name} is already booked by {overlapping.name} "
                    f"({overlapping.check_in_date} - {overlapping.check_out_date})."
                )

    def action_confirm(self):
        for rec in self:
            rec.state = 'reserved'

    def action_temp_reserve(self):
        for rec in self:
            rec.state = 'temp'

    def action_check_in(self):
        for rec in self:
            if not rec.room_id:
                raise UserError('Please assign a Room# before Check-In.')
            if rec.room_id.hk_status in ('dnr', 'repair'):
                raise UserError(f"Room {rec.room_id.name} is currently marked as {rec.room_id.hk_status.upper()}.")
            occupied = self.search([
                ('id', '!=', rec.id),
                ('room_id', '=', rec.room_id.id),
                ('state', '=', 'checked_in'),
            ], limit=1)
            if occupied:
                raise UserError(f"Room {rec.room_id.name} is still occupied by {occupied.name}.")
            rec.write({
                'state': 'checked_in',
                'actual_check_in': fields.Datetime.now(),
            })

    def action_check_out(self):
        for rec in self:
            if rec.state != 'checked_in':
                raise UserError('Only Checked-In reservations can be Checked Out.')
            rec.write({
                'state': 'checked_out',
                'actual_check_out': fields.Datetime.now(),
            })
            if rec.room_id:
                rec.room_id.hk_status = 'dirty'

    def action_no_show(self):
        for rec in self:
            rec.state = 'no_show'

    def action_cancel(self):
        for rec in self:
            if rec.state in ('checked_in', 'checked_out'):
                raise UserError('Cannot cancel a reservation that is already Checked In or Checked Out.')
            rec.state = 'cancelled'

    def action_reset_draft(self):
        for rec in self:
            rec.state = 'draft'
