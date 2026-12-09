from odoo import api, fields, models


class HotelRoom(models.Model):
    _name = 'hotel.room'
    _description = 'Hotel Room'
    _order = 'room_type_id, name'

    name = fields.Char(string='Room Number', required=True)
    room_type_id = fields.Many2one('hotel.room.type', string='Room Type', required=True, ondelete='restrict')
    floor = fields.Char(string='Floor')
    block = fields.Char(string='Block / Wing')
    hk_status = fields.Selection([
        ('clean', 'Clean'),
        ('dirty', 'Dirty'),
        ('touch_up', 'Touch Up'),
        ('inspect', 'Inspect'),
        ('repair', 'Repair'),
        ('dnr', 'DNR (Out of Order)'),
        ('house_use', 'House Use'),
    ], string='Housekeeping Status', default='clean', required=True)
    occupancy_status = fields.Selection([
        ('vacant', 'Vacant'),
        ('occupied', 'Occupied'),
    ], string='Occupancy', compute='_compute_occupancy_status')
    current_reservation_id = fields.Many2one(
        'hotel.reservation',
        string='Current Guest / Reservation',
        compute='_compute_occupancy_status',
    )
    notes = fields.Text(string='Remarks')
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ('name_uniq', 'unique(name)', 'Room number must be unique!'),
    ]

    def _compute_occupancy_status(self):
        Reservation = self.env['hotel.reservation']
        active_stays = Reservation.search([
            ('room_id', 'in', self.ids),
            ('state', '=', 'checked_in'),
        ])
        stay_by_room = {res.room_id.id: res for res in active_stays}
        for room in self:
            res = stay_by_room.get(room.id)
            room.current_reservation_id = res.id if res else False
            room.occupancy_status = 'occupied' if res else 'vacant'

    def action_set_clean(self):
        self.write({'hk_status': 'clean'})

    def action_set_dirty(self):
        self.write({'hk_status': 'dirty'})
