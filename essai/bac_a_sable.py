"""À importer avant tout essai qui ouvre Blender : il s'arrête si Blender pourrait écrire dans les vrais réglages de la personne.

Le module enregistre les préférences de Blender. Lancé avec --factory-startup, un essai remplacerait donc les siennes par des réglages d'usine.
--factory-startup n'en protège pas : il faut BLENDER_USER_RESOURCES, sur un dossier temporaire qui existe déjà."""
import os
import sys
import tempfile

import bpy


def dedans(chemin, dossier):
    chemin, dossier = (os.path.normcase(os.path.realpath(c)) for c in (chemin, dossier))
    try:
        return chemin != dossier and os.path.commonpath((chemin, dossier)) == dossier
    except ValueError:                                          # deux disques différents, sous Windows
        return False


def souci():
    bac = os.environ.get('BLENDER_USER_RESOURCES', '')
    if not bac:
        return "BLENDER_USER_RESOURCES n'est pas réglé"
    if not os.path.isdir(bac):
        return "le dossier de BLENDER_USER_RESOURCES n'existe pas : Blender l'ignorerait"
    if not dedans(bac, tempfile.gettempdir()):
        return f"BLENDER_USER_RESOURCES n'est pas dans le dossier temporaire ({tempfile.gettempdir()})"
    # ce que Blender utilise vraiment : d'autres réglages (BLENDER_USER_CONFIG…) peuvent passer devant
    for quoi in ('CONFIG', 'SCRIPTS', 'EXTENSIONS'):
        vrai = bpy.utils.user_resource(quoi)
        if vrai and not dedans(vrai, bac):
            return f"Blender écrirait quand même ailleurs ({quoi})"
    return None


non = souci()
if non:
    print(f"ARRÊT : {non}.\nCet essai enregistre des préférences de Blender. Crée un dossier temporaire vide, mets son chemin dans "
          "BLENDER_USER_RESOURCES, et relance.", file=sys.stderr, flush=True)
    os._exit(2)                                                 # pas sys.exit : Blender pourrait enregistrer en se fermant
