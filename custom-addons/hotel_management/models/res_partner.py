from odoo import fields, models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    is_hotel_guest = fields.Boolean(string='Hotel Guest')
    id_type = fields.Selection([
        ('ktp', 'KTP'),
        ('passport', 'Passport'),
        ('sim', 'SIM'),
        ('other', 'Other'),
    ], string='ID Type', default='ktp')
    id_number = fields.Char(string='ID / Passport Number')
    nationality_id = fields.Many2one('res.country', string='Nationality')
    date_of_birth = fields.Date(string='Date of Birth')
    gender = fields.Selection([
        ('male', 'Male'),
        ('female', 'Female'),
    ], string='Gender')

    is_travel_agent = fields.Boolean(string='Travel Agent / OTA')
    ta_code = fields.Char(string='Agent / OTA Code')
    default_commission = fields.Float(string='Default Commission (%)', digits=(5, 2))
    credit_allowed = fields.Boolean(
        string='Credit Allowed (City Ledger)',
        help='If enabled, reservations from this agent/corporate can be billed to City Ledger (AR).',
    )
