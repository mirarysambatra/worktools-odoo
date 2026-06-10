# -*- coding: utf-8 -*-
{
    'name': 'WorkTools - Gestion des Moyens de Travail',
    'version': '19.0.1.0.0',
    'category': 'Inventory',
    'summary': 'Gestion du matériel IT, EPI et outillage',
    'description': """
        Module de gestion des moyens de travail (matériel IT, EPI, outillage).
        Fonctionnalités :
        - Gestion des articles (référence, catégorie, état, quantité, localisation)
        - Gestion des affectations aux collaborateurs
        - Gestion des demandes avec workflow de validation
    """,
    'author': 'Candidat',
    'depends': ['base', 'mail'],
    'data': [
        'security/worktools_security.xml',
        'security/ir.model.access.csv',
        'data/worktools_sequence.xml',
        'views/worktools_article_views.xml',
        'views/worktools_affectation_views.xml',
        'views/worktools_demande_views.xml',
        'views/worktools_menu.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
