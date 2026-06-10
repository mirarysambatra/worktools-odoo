# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import ValidationError


class WorktoolsArticle(models.Model):
    _name = 'worktools.article'
    _description = 'Article WorkTools'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'reference asc'

    name = fields.Char(string='Désignation', required=True, tracking=True)
    reference = fields.Char(string='Référence', required=True, copy=False, tracking=True)
    categorie = fields.Selection(
        selection=[
            ('informatique', 'Matériel IT'),
            ('epi', 'EPI'),
            ('outillage', 'Outillage'),
            ('mobilier', 'Mobilier'),
            ('autre', 'Autre'),
        ],
        string='Catégorie', required=True, tracking=True, default='informatique',
    )
    etat = fields.Selection(
        selection=[
            ('disponible', 'Disponible'),
            ('affecte', 'Affecté'),
            ('hs', 'Hors Service (HS)'),
            ('perdu', 'Perdu'),
            ('vendu', 'Vendu'),
        ],
        string='État', required=True, default='disponible', tracking=True,
    )
    quantite = fields.Integer(string='Quantité', default=1, required=True)
    localisation = fields.Char(string='Localisation')
    description = fields.Text(string='Description')
    date_acquisition = fields.Date(string="Date d'acquisition", default=fields.Date.today)

    affectation_ids = fields.One2many('worktools.affectation', 'article_id', string='Affectations')
    demande_ids = fields.One2many('worktools.demande', 'article_id', string='Demandes')
    affectation_count = fields.Integer(string='Nb affectations', compute='_compute_affectation_count')

    @api.depends('affectation_ids')
    def _compute_affectation_count(self):
        for article in self:
            article.affectation_count = len(article.affectation_ids)

    @api.constrains('quantite')
    def _check_quantite(self):
        for article in self:
            if article.quantite < 0:
                raise ValidationError("La quantité ne peut pas être négative !")

    # Odoo 19 : utiliser models.Constraint au lieu de _sql_constraints
    _reference_unique = models.Constraint(
        'UNIQUE(reference)',
        'La référence doit être unique pour chaque article !',
    )

    def is_available_for_affectation(self):
        self.ensure_one()
        return self.etat not in ('hs', 'perdu', 'vendu')

    def name_get(self):
        result = []
        for article in self:
            name = f"[{article.reference}] {article.name}"
            result.append((article.id, name))
        return result
