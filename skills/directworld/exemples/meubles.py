"""Dix meubles complets, à copier et à changer. Aucun n'imite une marque : ils sont libres.

    import runpy
    E = runpy.run_path(r'…/directworld/exemples/meubles.py')['EXEMPLES']
    nom, matieres, cubes, reglages = E['canape']
    atelier.fabriquer(nom, matieres, cubes, **reglages)

Les aides C, uni, pieds, rond, coussin se prennent au même endroit : runpy.run_path(…)['rond'].
"""


def C(de, a, matiere, **k):
    return dict(de=de, a=a, matiere=matiere, **k)


def uni(couleur, grain=.05):
    return dict(couleur=couleur, grain=grain)


def pieds(x0, y0, x1, y1, h, m, e=2):
    """Quatre pieds aux coins d'un rectangle."""
    return [C((x, y, 0), (x + e, y + e, h), m) for x in (x0, x1 - e) for y in (y0, y1 - e)]


def rond(x, y, r, bas, haut, m, faces8=True, **k):
    """Un rond, sans rond : 4 boîtes tournées de 45° font 8 côtés (8 boîtes, 16 côtés). Chacune un rien moins haute : rien ne clignote."""
    n = 4 if faces8 else 8
    e = r * (.41421 if faces8 else .19891)
    return [C((x - r, y - e, bas + i * .04), (x + r, y + e, haut - i * .04), m, tour=(0, 0, 180 / n * i), **k) for i in range(n)]


def coussin(clair, fonce, l=14, h=10):
    """Un tissu bordé d'une couture : le bord plus foncé suffit à donner du volume."""
    return dict(dessin=['f' * l] + ['f' + 'c' * (l - 2) + 'f'] * (h - 2) + ['f' * l], couleurs=dict(c=clair, f=fonce))


BOIS, NOYER, METAL = uni('#a8743f', .08), uni('#5b3a22', .09), uni('#24262d', .04)
EXEMPLES = {}

# Dossier et coussins penchés, accoudoirs plus fins en bas qu'en haut, coussin de couleur vive : trois idées qui cassent le « bloc ».
EXEMPLES['canape'] = ("Canapé trois places", dict(tissu=uni('#2f6f8f'), sombre=uni('#24566f'), assise=coussin('#3a7f9f', '#2f6c89'), dos=coussin('#3a7f9f', '#2f6c89'),
                                                 vif=coussin('#f0b43c', '#cf9427', 8, 8), pied=NOYER),
    [C((2, 1.5, 2.5), (46, 15, 6), 'sombre')]
    + [C((x, 1, 6), (x + 13.8, 12, 9.5), 'tissu', faces=dict(dessus='assise', avant='assise')) for x in (3.2, 17.1, 31)]
    + [C((x, 11, 8.6), (x + 13.6, 14, 18.6), 'tissu', faces=dict(avant='dos'), tour=(-10, 0, 0)) for x in (3.3, 17.2, 31.1)]
    + [C((2.6, 14, 4), (45.4, 15.8, 16.5), 'sombre')]
    + [C((x, .6, 2.6), (x + 3, 15.4, 12), 'tissu') for x in (.4, 44.6)] + [C((x, .2, 12), (x + 3.6, 15.6, 13.4), 'tissu') for x in (0, 44.4)]
    + [C((5, 7.6, 9.2), (12, 9.6, 16), 'vif', tour=(-16, 0, 8))]
    + pieds(3, 2.5, 45, 14, 2.6, 'pied'), dict(categorie='Salon', clic='asseoir'))

EXEMPLES['fauteuil'] = ("Fauteuil", dict(tissu=uni('#c8643c'), assise=coussin('#d9764c', '#b95733', 10, 10), bois=BOIS),
    [C((2.6, 2, 5.5), (13.4, 13, 7.4), 'tissu'), C((3, 1.4, 7.4), (13, 11.6, 9.8), 'tissu', faces=dict(dessus='assise', avant='assise')),
     C((3, 11, 8.6), (13, 13.4, 21), 'tissu', faces=dict(avant='assise'), tour=(-12, 0, 0))]
    + [C((x, 2, 0), (x + 1.4, 3.6, 12), 'bois') for x in (1, 13.6)] + [C((x, 12, 0), (x + 1.4, 13.6, 11.8), 'bois', tour=(-8, 0, 0)) for x in (1, 13.6)]
    + [C((x, 1, 12), (x + 2, 14.4, 13), 'bois') for x in (.7, 13.3)], dict(categorie='Salon', clic='asseoir'))

# La couette déborde de 0,4 pixel sur les côtés, et son rabat clair la sépare de l'oreiller.
EXEMPLES['lit'] = ("Lit double", dict(bois=BOIS, fonce=NOYER, drap=uni('#efeae0', .02), couette=uni('#5f7f6b', .06), oreiller=coussin('#faf7f0', '#e2dccf', 12, 6)),
    [C((.2, 1, 2), (31.8, 30.1, 5.4), 'bois'), C((1, 1.6, 5.4), (31, 30, 9), 'drap'), C((.6, 1.2, 5.6), (31.4, 19, 9.8), 'couette'), C((.4, 18.8, 6.4), (31.6, 21.6, 10.2), 'drap')]
    + [C((x, 23, 9), (x + 12.6, 29.4, 11.6), 'oreiller', tour=(9, 0, 0)) for x in (2.4, 17)]
    + [C((.3, 30.2, 0), (31.7, 31.9, 17.1), 'fonce'), C((0, 29.9, 17), (32, 32, 18.4), 'bois')] + [C((x, 29.8, 5), (x + 9.4, 30.4, 15.6), 'bois') for x in (1, 11.3, 21.6)]
    + pieds(1, 2, 31, 30, 2.2, 'fonce'), dict(categorie='Chambre', clic='asseoir'))

# « rond » : 4 boîtes croisées font un octogone. Un dégradé dessiné sur l'abat donne la lumière.
EXEMPLES['lampadaire'] = ("Lampadaire", dict(metal=METAL, abat=dict(dessin=['o', 'j', 'j', 'j', 'b'], couleurs=dict(o='#d9a94e', j='#f6d88a', b='#fff0bd')), laiton=uni('#c99a45', .03)),
    rond(8, 8, 4, 0, 1.2, 'metal') + [C((7.4, 7.4, 1.2), (8.6, 8.6, 22), 'metal'), C((7, 7, 21), (9, 9, 22.6), 'laiton')]
    + rond(8, 8, 5.4, 22.4, 30, 'abat') + [C((10.2, 7.8, 18.4), (10.5, 8.1, 22.5), 'laiton')], dict(categorie='Éclairage', solide=False))

_L = dict(dessin=['rrbbjgvvbrjj', 'rrbbjgvvbrjj', 'wwbbjgwwbrjj', 'rrbbjgvvbrjj', 'rrbbjgvvbrjj'], couleurs=dict(r='#a8443a', b='#2f5f8a', j='#d9a83e', g='#4f7f4a', v='#6a4a86', w='#eadfc8'))
# Chaque rangée de livres a sa largeur et son retrait ; un livre penché et un objet cassent la répétition.
EXEMPLES['bibliotheque'] = ("Bibliothèque", dict(bois=BOIS, fond=NOYER, livres=_L, rouge=uni('#a8443a'), pot=uni('#e8e2d6', .02), vert=uni('#5a9142', .16)),
    [C((.3, 5, 0), (1.6, 15, 30.8), 'bois'), C((14.4, 5, 0), (15.7, 15, 30.8), 'bois'), C((1.4, 14.2, 0), (14.6, 14.8, 30.6), 'fond'), C((1.4, 5.6, 0), (14.6, 14.2, 1.6), 'bois'), C((0, 4.6, 30.8), (16, 15.4, 32), 'bois')]
    + [C((1.4, 5.4, z), (14.6, 14.2, z + 1.2), 'bois') for z in (9.4, 17.2, 25)]
    + [C((1.6, 7, 1.6), (13, 13, 8.4), 'pot', faces=dict(avant='livres')), C((1.6, 7.6, 10.6), (9.8, 13.4, 16.2), 'pot', faces=dict(avant='livres')), C((10.7, 7.4, 10.5), (12, 13, 16.3), 'rouge', tour=(0, -14, 0)),
       C((5.8, 6.8, 18.4), (14.4, 13, 24), 'pot', faces=dict(avant='livres')), C((2.2, 8, 18.4), (4.8, 10.6, 21), 'pot'), C((1.9, 7.7, 20.9), (5.1, 10.9, 23.6), 'vert', tour=(0, 0, 20)),
       C((1.6, 7.2, 26.2), (12, 13, 30.5), 'pot', faces=dict(avant='livres'))], dict(categorie='Rangement', clic='coffre', rangees=3))

# Des feuilles en plaques, dessinées avec de la transparence : bien plus fin que des cubes verts.
_F = dict(dessin=['....vv....', '..vvVVvv..', '.vVVccVVv.', 'vVVVccVV.v', 'vV.VccVVVv', '.VVVccV.V.', '.vVVccVVv.', '..vVccVv..', '...vccv...', '....cc....'],
          couleurs={'.': '#00000000', 'v': '#3f7d3a', 'V': '#56a04a', 'c': '#8cc56e'})
EXEMPLES['plante'] = ("Grande plante", dict(pot=uni('#d8cfc0', .03), bord=uni('#c4b9a7', .03), terre=uni('#4a3426', .15), tige=uni('#6d8a45', .06), feuille=_F),
    [C((4, 4, 0), (12, 12, 7), 'pot'), C((3.4, 3.4, 7), (12.6, 12.6, 9), 'bord'), C((4.4, 4.4, 8.6), (11.6, 11.6, 9.2), 'terre')]
    + [C((7.5, 7.5, 9), (8.5, 8.5, 9 + h), 'tige', tour=(0, p, a)) for h, p, a in ((13, 0, 0), (9, 14, 0), (9, -14, 0))]
    + [C((8 + x - t, 8 + y, z), (8 + x + t, 8 + y, z + 2 * t), 'feuille', tour=(p, 0, a)) for x, y, z, t, p, a in
       ((0, -3, 18, 5, -38, 0), (4, 1, 15, 4.6, -40, 90), (-4, 1, 16, 4.6, -40, -90), (0, 4, 17, 5, -36, 180), (3, -3, 11, 4, -52, 45), (-3, -3, 12, 4, -50, -45), (0, 0, 21, 4.4, -12, 25))],
    dict(categorie='Plantes', solide=False))

_E = dict(dessin=['nnnnnnnnnnnnnnnn', 'nbbbbbnggggggggn', 'nbbbbbnnnnnnnnnn', 'nnnnnnnwwwwwwnnn', 'nggggnnwwwwnnnnn', 'nggnnnnnnnnnnnnn', 'nggggnnoooooooon', 'nnnnnnnoooooooon', 'nnnnnnnnnnnnnnnn'],
          couleurs=dict(n='#172033', b='#3f86c9', g='#4a5670', w='#c9d6e8', o='#e39a4a'))
EXEMPLES['bureau'] = ("Bureau", dict(plateau=BOIS, blanc=uni('#eceae4', .02), noir=METAL, ecran=_E, touches=dict(dessin=['gwgwgwgwgwgw', 'wgwgwgwgwgwg', 'gwgwgwgwgwgw', 'gggwwwwwwggg'], couleurs=dict(g='#3a3e48', w='#565c69'))),
    [C((0, 0, 12), (32, 16, 13.4), 'plateau'), C((.8, 1.4, 0), (9, 14.8, 12), 'blanc')] + [C((1.4, .9, z), (8.4, 1.4, z + 3.2), 'blanc') for z in (.8, 4.5, 8.2)]
    + [C((4, .5, z), (5.8, .95, z + .5), 'noir') for z in (2.3, 6, 9.7)] + [C((29.6, y, 0), (31, y + 1.4, 12), 'noir') for y in (1.2, 13.4)]
    + [C((12, 9.4, 16.6), (28, 10.4, 25.6), 'noir', faces=dict(avant='ecran')), C((19.2, 10.2, 14), (20.8, 11.2, 20), 'noir'), C((17, 8.6, 13.4), (23, 12.4, 14), 'noir'),
       C((14, 3, 13.4), (24, 6.4, 13.9), 'noir', faces=dict(dessus='touches')), C((25.6, 3.6, 13.4), (27, 5.8, 14), 'blanc'), C((3, 6, 13.4), (5.4, 8.4, 16.4), 'blanc')],
    dict(categorie='Bureau'))

EXEMPLES['evier'] = ("Évier de cuisine", dict(porte=uni('#e9e6df', .02), creux=uni('#cfcac0', .02), plan=uni('#4a4d55', .07), inox=uni('#aeb6bf', .03), fond=uni('#8b949e', .03), eau=uni('#7cc4e4', .05), noir=METAL),
    [C((.2, 2.4, 0), (15.8, 15.8, 1.6), 'noir'), C((.1, 1.2, 1.6), (15.9, 15.9, 13.6), 'creux')] + [C((x, .6, 2.2), (x + 7.4, 1.2, 13), 'porte') for x in (.4, 8.2)]
    + [C((x, .1, 6.4), (x + .5, .65, 9.4), 'noir') for x in (6.7, 8.8)]
    + [C((0, 0, 13.6), (16, 3, 15), 'plan'), C((0, 12.4, 13.6), (16, 16, 15), 'plan'), C((0, 3, 13.6), (2.4, 12.4, 15), 'plan'), C((13.6, 3, 13.6), (16, 12.4, 15), 'plan'),
       C((2.4, 3, 13.61), (13.6, 12.4, 13.8), 'eau')]
    + [C((2, 2.6, 15), (14, 3.2, 15.3), 'inox'), C((2, 12.2, 15), (14, 12.8, 15.3), 'inox'), C((2, 3.2, 15), (2.6, 12.2, 15.3), 'inox'), C((13.4, 3.2, 15), (14, 12.2, 15.3), 'inox'),
       C((7.4, 13.4, 15), (8.6, 14.6, 21), 'inox'), C((7.5, 7.6, 20.4), (8.5, 14.4, 21.4), 'inox'), C((7.6, 7.7, 19.2), (8.4, 8.5, 20.4), 'inox'), C((9.6, 13.5, 15), (10.4, 14.3, 16.8), 'inox')],
    dict(categorie='Cuisine', clic='coffre', rangees=1))

EXEMPLES['table_basse'] = ("Table basse", dict(verre=dict(couleur='#bfe3ea66'), noyer=NOYER, bois=BOIS, livre=uni('#c9553f'), page=uni('#f3ecdc', .02), tasse=uni('#f4f1ea', .02), cafe=uni('#4a2c1c')),
    [C((0, 0, 7.4), (32, 16, 8.2), 'verre'), C((1.6, 1.6, 2.4), (30.4, 14.4, 3.2), 'bois')] + pieds(.8, .8, 31.2, 15.2, 7.4, 'noyer', 1.6)
    + [C((2.4, 1.2, 6.4), (29.6, 2, 7.3), 'noyer'), C((2.4, 14, 6.4), (29.6, 14.8, 7.3), 'noyer'),
       C((6, 4.4, 8.2), (13, 9.4, 8.7), 'livre'), C((6.2, 4.6, 8.7), (12.9, 9.2, 9.3), 'page'), C((6, 4.4, 9.3), (13, 9.4, 9.7), 'livre'),
       C((21, 7, 8.2), (24, 10, 11), 'tasse'), C((21.4, 7.4, 10.9), (23.6, 9.6, 11.1), 'cafe'), C((24, 8.1, 9), (24.9, 8.9, 10.3), 'tasse')], dict(categorie='Salon'))

# Pendu au plafond : le haut du meuble touche le plafond, tout seul.
EXEMPLES['suspension'] = ("Suspension", dict(vert=uni('#2f7a6d', .04), noir=METAL, laiton=uni('#c99a45', .03), ampoule=dict(couleur='#fff1c4')),
    rond(8, 8, 2.4, 15.2, 16, 'noir') + [C((7.7, 7.7, 8), (8.3, 8.3, 15.3), 'noir')] + rond(8, 8, 1.6, 6.6, 8.4, 'laiton')
    + rond(8, 8, 3.6, 4.6, 6.8, 'vert') + rond(8, 8, 6, 2, 4.7, 'vert') + rond(8, 8, 1.8, .4, 2.1, 'ampoule'),
    dict(categorie='Éclairage', pose='plafond', solide=False))
