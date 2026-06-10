# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import UserError


class WorktoolsDemande(models.Model):
    """
    Modèle pour gérer les demandes internes d'articles.
    Workflow : Brouillon (création) → En validation → Validée → Attribuée
    Un responsable peut valider ou refuser la demande.
    """
    _name = 'worktools.demande'
    _description = 'Demande d\'Article WorkTools'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date_demande desc'

    # ─── Champs principaux ────────────────────────────────────────────────────

    name = fields.Char(
        string='Référence demande',
        required=True,
        copy=False,
        readonly=True,
        default='New',
        tracking=True,
    )

    demandeur_id = fields.Many2one(
        comodel_name='res.partner',
        string='Demandeur',
        required=True,
        tracking=True,
        default=lambda self: self.env.user.partner_id,
        help="La personne qui fait la demande"
    )

    article_id = fields.Many2one(
        comodel_name='worktools.article',
        string='Article demandé',
        required=True,
        tracking=True,
    )

    quantite_demandee = fields.Integer(
        string='Quantité demandée',
        default=1,
        required=True,
    )

    motif = fields.Text(
        string='Motif de la demande',
        required=True,
        help="Justification de la demande"
    )

    # ─── Workflow : état de la demande ────────────────────────────────────────
    # Workflow : creation (brouillon) → validation → attribution

    state = fields.Selection(
        selection=[
            ('brouillon', 'Brouillon'),       # Création
            ('en_validation', 'En validation'), # Soumis pour validation
            ('validee', 'Validée'),             # Approuvé
            ('attribuee', 'Attribuée'),          # Article attribué
            ('refusee', 'Refusée'),             # Rejeté
        ],
        string='État',
        default='brouillon',
        tracking=True,
        required=True,
    )

    # ─── Champs dates ─────────────────────────────────────────────────────────

    date_demande = fields.Datetime(
        string='Date de demande',
        default=fields.Datetime.now,
        readonly=True,
    )

    date_validation = fields.Datetime(
        string='Date de validation',
        readonly=True,
        tracking=True,
    )

    date_attribution = fields.Datetime(
        string='Date d\'attribution',
        readonly=True,
        tracking=True,
    )

    # ─── Responsable validation ───────────────────────────────────────────────

    validateur_id = fields.Many2one(
        comodel_name='res.users',
        string='Validé par',
        readonly=True,
        tracking=True,
    )

    motif_refus = fields.Text(
        string='Motif de refus',
        tracking=True,
    )

    # Lien vers l'affectation créée
    affectation_id = fields.Many2one(
        comodel_name='worktools.affectation',
        string='Affectation liée',
        readonly=True,
    )

    # ─── Séquence automatique ─────────────────────────────────────────────────

    @api.model_create_multi
    def create(self, vals_list):
        """Génère automatiquement la référence de la demande."""
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'worktools.demande'
                ) or 'New'
        return super().create(vals_list)

    # ─── Actions du workflow ──────────────────────────────────────────────────

    def action_soumettre(self):
        """
        ÉTAPE 1 : Soumettre la demande pour validation.
        Brouillon → En validation
        """
        for demande in self:
            if demande.state != 'brouillon':
                raise UserError("Seules les demandes en brouillon peuvent être soumises !")
            demande.write({'state': 'en_validation'})
            # Envoyer un message dans le chatter
            demande.message_post(
                body=f"Demande soumise pour validation par {self.env.user.name}",
                message_type='notification',
            )

    def action_valider(self):
        """
        ÉTAPE 2 : Valider la demande.
        En validation → Validée
        """
        for demande in self:
            if demande.state != 'en_validation':
                raise UserError("Seules les demandes 'En validation' peuvent être validées !")
            demande.write({
                'state': 'validee',
                'validateur_id': self.env.user.id,
                'date_validation': fields.Datetime.now(),
            })
            demande.message_post(
                body=f"Demande validée par {self.env.user.name}",
                message_type='notification',
            )

    def action_refuser(self):
        """
        Refuser la demande avec un motif.
        En validation → Refusée
        """
        for demande in self:
            if demande.state != 'en_validation':
                raise UserError("Seules les demandes 'En validation' peuvent être refusées !")
            demande.write({
                'state': 'refusee',
                'validateur_id': self.env.user.id,
                'date_validation': fields.Datetime.now(),
            })
            demande.message_post(
                body=f"Demande refusée par {self.env.user.name}",
                message_type='notification',
            )

    def action_attribuer(self):
        """
        ÉTAPE 3 : Attribuer l'article en créant une affectation automatiquement.
        Validée → Attribuée
        """
        for demande in self:
            if demande.state != 'validee':
                raise UserError("Seules les demandes validées peuvent être attribuées !")

            # Vérifier que l'article est disponible
            if not demande.article_id.is_available_for_affectation():
                raise UserError(
                    f"L'article '{demande.article_id.name}' n'est plus disponible !"
                )

            # Créer automatiquement une affectation
            affectation = self.env['worktools.affectation'].create({
                'article_id': demande.article_id.id,
                'collaborateur_id': demande.demandeur_id.id,
                'quantite_affectee': demande.quantite_demandee,
                'notes': f"Créée automatiquement depuis la demande {demande.name}",
            })

            # Mettre à jour l'état de l'article
            demande.article_id.write({'etat': 'affecte'})

            demande.write({
                'state': 'attribuee',
                'affectation_id': affectation.id,
                'date_attribution': fields.Datetime.now(),
            })
            demande.message_post(
                body=f"Article attribué. Affectation créée : {affectation.numero}",
                message_type='notification',
            )

    def action_remettre_brouillon(self):
        """Remettre en brouillon (pour correction)."""
        for demande in self:
            if demande.state in ('attribuee',):
                raise UserError("Une demande attribuée ne peut pas être remise en brouillon !")
            demande.write({'state': 'brouillon'})
