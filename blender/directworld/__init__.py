"""DirectWorld : aménager une zone d'un serveur Minecraft depuis Blender. Onglet « DirectWorld » de la barre de côté (touche N).

/directworld exporter <nom> en jeu → « Ouvrir » ici → placer les meubles → « Envoyer la zone » → /directworld poser <nom>."""
bl_info = {'name': 'DirectWorld', 'author': 'DirectWorld', 'version': (0, 10, 4), 'blender': (4, 2, 0),
           'location': '3D View > N > DirectWorld', 'description': "Furnish an area of a Minecraft server", 'category': 'Object'}


def register():
    from . import panneau
    panneau.register()


def unregister():
    from . import panneau
    panneau.unregister()
