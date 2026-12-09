from odoo import api, fields, models


class HotelRoomType(models.Model):
    _name = 'hotel.room.type'
    _description = 'Hotel Room Type'
    _order = 'sequence, name'

    name = fields.Char(string='Room Type', required=True)
    code = fields.Char(string='Code', required=True)
    sequence = fields.Integer(string='Sequence', default=10)
    base_occupancy = fields.Integer(string='Base Occupancy', default=2, required=True)
    max_occupancy = fields.Integer(string='Max Occupancy', default=3, required=True)
    max_children = fields.Integer(string='Max Children', default=1)
    description = fields.Text(string='Description')
    room_ids = fields.One2many('hotel.room', 'room_type_id', string='Rooms')
    room_count = fields.Integer(string='Total Rooms', compute='_compute_room_count', store=True)
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ('code_uniq', 'unique(code)', 'Room Type code must be unique!'),
    ]

    @api.depends('room_ids')
    def _compute_room_count(self):
        for rec in self:
            rec.room_count = len(rec.room_ids)
