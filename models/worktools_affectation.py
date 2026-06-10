# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError


class WorktoolsAffectation(models.Model):
    _name = 'worktools.affectation'
    _description = "Affectation d'Article"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date_affectation desc'

    numero = fields.Char(
        string="Numéro d'affectation", required=True, copy=False,
        readonly=True, default='New', tracking=True,
    )
    article_id = fields.Many2one(
        'worktools.article', string='Article', required=True,
        tracking=True, ondelete='restrict',
    )
    collaborateur_id = fields.Many2one(
        'res.partner', string='Collaborateur', required=True,
        tracking=True, domain="[('is_company', '=', False)]",
    )
    statut = fields.Selection(
        selection=[('en_cours', 'En cours'), ('restitue', 'Restitué')],
        string='Statut', default='en_cours', required=True, tracking=True,
    )
    date_affectation = fields.Date(string="Date d'affectation", default=fields.Date.today, required=True)
    date_restitution = fields.Date(string='Date de restitution', tracking=True)
    quantite_affectee = fields.Integer(string='Quantité affectée', default=1, required=True)
    notes = fields.Text(string='Notes')
    article_etat = fields.Selection(related='article_id.etat', string="État de l'article", readonly=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('numero', 'New') == 'New':
                vals['numero'] = self.env['ir.sequence'].next_by_code('worktools.affectation') or 'New'
        return super().create(vals_list)

    @api.constrains('article_id', 'statut')
    def _check_article_disponible(self):
        for affectation in self:
            if not affectation.article_id.is_available_for_affectation():
                raise ValidationError(
                    f"L'article '{affectation.article_id.name}' est en état "
                    f"'{affectation.article_id.etat}' et ne peut pas être affecté !"
                )

    def action_restituer(self):
        for affectation in self:
            affectation.write({'statut': 'restitue', 'date_restitution': fields.Date.today()})
            affectation.article_id.write({'etat': 'disponible'})
        return True

    def action_affecter(self):
        for affectation in self:
            if not affectation.article_id.is_available_for_affectation():
                raise UserError(f"L'article '{affectation.article_id.name}' n'est pas disponible !")
            affectation.article_id.write({'etat': 'affecte'})
        return True

    # Odoo 19 : models.Constraint
    _numero_unique = models.Constraint(
        'UNIQUE(numero)',
        "Le numéro d'affectation doit être unique !",
    )
