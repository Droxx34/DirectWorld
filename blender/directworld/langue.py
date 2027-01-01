"""Le français ou l'anglais, selon Blender et l'ordinateur ; choisi une fois, au démarrage.

Le français est le texte d'origine, écrit sur place : tr("Zone « {} » ouverte", nom). Une phrase sans anglais reste en français."""
import os
import plistlib
import sys

CHOIX = ('auto', 'fr', 'en')


def _fichier():
    import bpy
    return os.path.join(bpy.utils.user_resource('CONFIG'), 'directworld_langue.txt')


def choix():
    """Le choix fait dans les préférences du module, sinon « auto »."""
    try:
        with open(_fichier(), encoding='utf-8') as f:
            t = f.read().strip()
    except (OSError, ImportError):
        return 'auto'
    return t if t in CHOIX else 'auto'


def choisir(c):
    f = _fichier()
    os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f, 'w', encoding='utf-8') as w:
        w.write(c)


def _ordinateur():
    """La langue de l'ordinateur : « fr… » ou autre chose."""
    try:
        if sys.platform == 'win32':
            import ctypes
            return 'fr' if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3ff == 0x0c else 'en'
        if sys.platform == 'darwin':
            with open(os.path.expanduser('~/Library/Preferences/.GlobalPreferences.plist'), 'rb') as f:
                return plistlib.load(f)['AppleLanguages'][0]
        with open('/proc/self/environ', encoding='utf-8', errors='replace') as f:          # Blender change LANG pour lui : lire celui d'avant
            avant = dict(v.partition('=')[::2] for v in f.read().split('\0'))
        return avant.get('LC_ALL') or avant.get('LC_MESSAGES') or avant.get('LANG') or 'en'
    except Exception:          # une langue introuvable ne doit jamais empêcher le module de démarrer
        pass
    return 'en'


def _blender():
    try:
        import bpy
        return bpy.app.translations.locale or ''
    except (ImportError, AttributeError):
        return ''


def en_anglais():
    """Beaucoup gardent Blender en anglais sur un ordinateur en français : ils ont le français. Blender dans une autre langue : l'anglais."""
    c = choix()
    if c != 'auto':
        return c == 'en'
    b = _blender().lower()
    return not (b.startswith('fr') or b[:2] in ('', 'en') and _ordinateur().lower().startswith('fr'))


ANGLAIS = en_anglais()


def tr(texte, *valeurs):
    t = EN.get(texte, texte) if ANGLAIS else texte
    return t.format(*valeurs) if valeurs else t


def autre(texte):
    """Ce texte dans la langue qui n'est pas celle d'ici."""
    return texte if ANGLAIS else EN.get(texte, texte)


EN = {
    "Meuble : ": "Furniture: ",
    "« {} » : « de » doit être le petit coin, « a » le grand": '"{}": "de" must be the lower corner and "a" the upper one',
    "« {} » : toutes les lignes du dessin doivent avoir la même longueur": '"{}": every line of the drawing must have the same length',
    "« {} » et « {} », axe {}": '"{}" and "{}", axis {}',
    "« {} » : forme inconnue ({}) ; « boule » ou « cylindre »": '"{}": unknown shape ({}); use "boule" (sphere) or "cylindre" (cylinder)',
    "{} px en {}": "{} px in {}",
    "Trop d'images différentes : simplifie les textures": "Too many different images: simplify the textures",
    "Rien sous le milieu du meuble pour s'asseoir": "Nothing to sit on under the middle of the furniture",
    "Écris la commande à lancer au clic": "Enter the command to run on click",
    "Donne-lui un nom": "Give it a name",
    "{} cubes : {} au plus": "{} cubes: {} at most",
    "{} faces lisses : {} au plus": "{} smooth faces: {} at most",
    "Trop grand : {} blocs au plus de chaque côté": "Too big: {} blocks at most on each side",
    "{} endroits où deux faces se touchent à plat : ça clignotera, décale de 0,2 pixel": "{} spots where two faces lie flat on each other: they will flicker, move one by 0.2 pixel",
    "{} endroit où deux faces se touchent à plat : ça clignotera, décale de 0,2 pixel": "{} spot where two faces lie flat on each other: it will flicker, move one by 0.2 pixel",
    "Un cube tourné est trop long pour Minecraft": "A rotated cube is too long for Minecraft",
    "Toutes les matières sont transparentes": "All the materials are transparent",
    "Rien à envoyer": "Nothing to send",
    "{} cubes : un peu lourd, à poser en petit nombre": "{} cubes: a bit heavy, place only a few",
    "{} faces lisses : un peu lourd, à poser en petit nombre": "{} smooth faces: a bit heavy, place only a few",
    "Dépasse de ses blocs : {}": "Sticks out of its blocks: {}",
    "Tient dans ses blocs": "Fits in its blocks",
    "Un cube penché dans deux sens : il faut Minecraft 1.21.11 (serveur en {})": "A cube is tilted in two directions: this needs Minecraft 1.21.11 (server is on {})",
    " : il faut Minecraft 26.1": ": this needs Minecraft 26.1",
    " (serveur en {})": " (server is on {})",
    ", ouvre d'abord une zone du serveur": ", first open an area from the server",
    "{} cubes": "{} cubes",
    "{} cube": "{} cube",
    "{} faces lisses": "{} smooth faces",
    "largeur": "width",
    "profondeur": "depth",
    "hauteur": "height",
    "Avec Minecraft {}, un cube se tourne de 22,5° en 22,5°": "With Minecraft {}, a cube turns in steps of 22.5°",
    "« {} »": '"{}"',
    " et {} autres ne sont pas des cubes": " and {} others are not cubes",
    " n'est pas un cube": " is not a cube",
    "Cherche les zones exportées sur le serveur": "Look for exported areas on the server",
    "Donne à Blender l'accès aux fichiers d'un serveur hébergé ailleurs (SFTP ou FTP), avec rclone": "Give Blender access to the files of a hosted server (SFTP or FTP), with rclone",
    "Prend la zone sur le serveur et la montre": "Fetch the area from the server and show it",
    "Page du catalogue": "Catalogue page",
    "Montre cette catégorie": "Show this category",
    "Choisir ce meuble": "Choose this item",
    "Claude regarde les images des meubles que leur nom ne suffit pas à ranger. Le coût estimé s'affiche d'abord": "Claude looks at pictures of the items whose name is not enough to sort them. The estimated cost is shown first",
    "N'attend plus la réponse de Claude": "Stop waiting for Claude's answer",
    "Le meuble suit la souris. Clic : poser. Maj + clic : poser et continuer. R : tourner. Échap : arrêter": "The item follows the mouse. Click: place. Shift + click: place and go on. R: rotate. Esc: stop",
    "Tourne les meubles choisis": "Rotate the selected items",
    "Enlève les meubles choisis": "Remove the selected items",
    "Choisit ce meuble dans la vue": "Select this item in the view",
    "Copie ce texte": "Copy this text",
    "Envoie les meubles placés ; rien ne change en jeu avant /directworld poser": "Send the arranged furniture; nothing changes in game until /directworld place",
    "Tourne la flèche bleue : elle montre l'avant du meuble": "Turn the blue arrow: it shows the front of the furniture",
    "Envoie le meuble choisi ; il entre au catalogue avec /directworld ajouter, en jeu": "Send the selected furniture; it joins the catalogue with /directworld add, in game",
    "{} meubles": "{} items",
    "{} meuble": "{} item",
    "Zone ouverte": "Area opened",
    "Actualiser": "Refresh",
    "Relier un serveur à distance": "Connect a remote server",
    "Ouvrir": "Open",
    " · {} de ton dernier envoi": " · {} from your last send",
    "Page": "Page",
    "Catégorie": "Category",
    "Choisir": "Choose",
    "Trier avec Claude": "Sort with Claude",
    "Arrêter": "Stop",
    "Ajouter dans la zone": "Add to the area",
    "Tourner": "Rotate",
    "Supprimer": "Delete",
    "Montrer": "Show",
    "Copier": "Copy",
    "Envoyer la zone": "Send area",
    "Avant": "Front",
    "Envoyer ce meuble": "Send this furniture",
    "Zone": "Area",
    "Catalogue du serveur": "Server catalogue",
    "Meuble choisi": "Selected item",
    "Rangement": "Sorting",
    "Envoyer en jeu": "Send to the game",
    "Nouveau meuble": "New furniture",
    "La langue du panneau ; change au prochain démarrage de Blender": "Language of the panel; changes the next time Blender starts",
    "Dossier « plugins » du serveur": 'Server "plugins" folder',
    "Un dossier de ce PC (serveur local, lecteur réseau), ou « nom:chemin/plugins » d'un accès rclone déjà réglé": 'A folder on this computer (local server, network drive), or "name:path/plugins" of an rclone remote that is already set up',
    "Le programme rclone, si le serveur est à distance": "The rclone program, if the server is remote",
    "Dossier de travail": "Working folder",
    "Jeu Minecraft": "Minecraft game",
    "Le fichier .jar de la version du serveur ; vide : trouvé tout seul": "The .jar file of the server's version; empty: found automatically",
    "Pack de textures": "Resource pack",
    "Le pack du serveur (.zip) ; vide : pris sur le serveur": "The server's pack (.zip); empty: taken from the server",
    "Le nom donné à /directworld exporter": "The name given to /directworld export",
    "Couper à": "Cut at",
    "Cache tout ce qui est au-dessus de cette hauteur": "Hide everything above this height",
    "Rechercher un meuble": "Search for an item",
    "Change la catégorie du meuble choisi ; ton choix gagne toujours": "Change the category of the chosen item; your choice always wins",
    "Au pixel près": "Pixel precise",
    "Les nouveaux meubles se placent au pixel, à n'importe quel angle": "New items are placed to the pixel, at any angle",
    "Décalage au pixel et angle libre, comme on le voit ici": "Offset to the pixel and free angle, exactly as seen here",
    "Nom en jeu": "Name in game",
    "Le nom affiché en jeu ; il donne aussi celui des commandes": "The name shown in game; the commands use it too",
    "Se pose": "Goes on",
    "Larg.": "W",
    "Prof.": "D",
    "Haut.": "H",
    "On ne passe pas au travers": "Blocks players",
    "Au clic": "On click",
    "Lignes du coffre": "Chest rows",
    "Commande": "Command",
    "Par exemple « spawn » ; <player> : le nom du joueur": "For example \"spawn\"; <player>: the player's name",
    "Lecture du serveur…": "Reading the server…",
    "Type": "Type",
    "Adresse": "Address",
    "Telle que l'hébergeur l'écrit ; « adresse:port » marche aussi": 'As your host writes it; "address:port" works too',
    "Port": "Port",
    "Utilisateur": "User",
    "Mot de passe": "Password",
    "Connexion au serveur…": "Connecting to the server…",
    "Ouverture de « {} »…": 'Opening "{}"…',
    ", {} plus au catalogue": ", {} no longer in the catalogue",
    "La demande est copiée : colle-la à ton Claude relié à Blender. Rien n'est dépensé avant": "The request is copied: paste it to your Claude connected to Blender. Nothing is spent before that",
    "Tri arrêté": "Sorting stopped",
    "Déplacer le meuble choisi au lieu d'en ajouter un": "Move the selected item instead of adding one",
    "Clic : poser. R : tourner. Échap : arrêter": "Click: place. R: rotate. Esc: stop",
    "Envoi…": "Sending…",
    "poser": "place",
    "annuler": "undo",
    "Blocs occupés": "Blocks used",
    "Vide : trouvé tout seul": "Empty: found automatically",
    "Écris la commande à lancer": "Enter the command to run",
    "Ces lignes sont chez ton hébergeur, page SFTP ou FTP": "Your host shows these details on its SFTP or FTP page",
    " : lance cette version une fois, ou indique son fichier .jar dans les préférences": ": start this version once, or set its .jar file in the preferences",
    "Ouvrir la zone": "Open area",
    "Tous les meubles sont déjà rangés": "Every item is already sorted",
    "Trier {} avec Claude": "Sort {} with Claude",
    "Trier": "Sort",
    "Leur nom ne suffit pas. Claude regarde leurs images et les range.": "Their name is not enough. Claude looks at their pictures and sorts them.",
    "Images à regarder": "Pictures to look at",
    "Coût estimé": "Estimated cost",
    "environ {} tokens": "about {} tokens",
    "Estimation seulement : le vrai coût dépend du modèle et de la conversation.": "Only an estimate: the real cost depends on the model and the conversation.",
    "Un meuble incertain reste dans « À trier ». Ton serveur ne change pas.": 'An uncertain item stays in "To sort". Your server does not change.',
    "Claude a rangé {}": "Claude sorted {}",
    "Réponse de Claude illisible : {}": "Cannot read Claude's answer: {}",
    "Le meuble choisi suit la souris. ": "The selected item follows the mouse. ",
    "Le meuble suit la souris. ": "The item follows the mouse. ",
    "Clic : poser  ·  Maj + clic : poser et continuer  ·  R : tourner (Maj + R : dans l'autre sens)  ·  Échap : arrêter": "Click: place  ·  Shift + click: place and go on  ·  R: rotate (Shift + R: the other way)  ·  Esc: stop",
    "Copié : ": "Copied: ",
    "Serveur sur ce PC : indique son dossier « plugins » dans les préférences du module": 'Server on this computer: set its "plugins" folder in the add-on preferences',
    "Clique sur « Ouvrir » pour recharger les meubles": 'Click "Open" to reload the furniture',
    "La place est libre": "The spot is free",
    "{} rangés par leur nom, sans token": "{} sorted by name, no tokens",
    "En attente de Claude : {}": "Waiting for Claude: {}",
    "Puis en jeu :": "Then in game:",
    "Demande un meuble à Claude, ou fais-le en cubes (1 mètre = 1 bloc). Puis sélectionne tous ses objets.": "Ask Claude for a piece of furniture, or build it from cubes (1 metre = 1 block). Then select all its objects.",
    "ajouter": "add",
    "donner": "give",
    "retirer": "remove",
    "Le pack se refait : les joueurs connectés le reçoivent à nouveau.": "The pack is rebuilt: connected players receive it again.",
    "Au sol": "Floor",
    "Au mur": "Wall",
    "Le dos du meuble touche le mur": "The back of the furniture touches the wall",
    "Au plafond": "Ceiling",
    "Le haut du meuble touche le plafond": "The top of the furniture touches the ceiling",
    "Rien": "Nothing",
    "S'asseoir": "Sit down",
    "Une place par bloc de large": "One seat per block of width",
    "Ouvrir un coffre": "Open a chest",
    "Un coffre partagé par tous": "One chest shared by everyone",
    "Lancer une commande": "Run a command",
    "Le joueur qui clique la lance, avec ses droits à lui": "The player who clicks runs it, with their own permissions",
    "Matière « {} » : couleur unie sur une forme lisse": 'Material "{}": plain colour on a smooth shape',
    "Matière « {} » trop compliquée : sa couleur unie est gardée": 'Material "{}" is too complex: its plain colour is kept',
    "Aucune zone : en jeu, /directworld exporter <nom>": "No area: in game, /directworld export <name>",
    "Le plus courant": "The most common",
    "Sans protection : le mot de passe passe en clair": "Not protected: the password is sent in clear text",
    "FTP protégé": "Protected FTP",
    "Ouvrir la zone ?": "Open the area?",
    "Ce qui n'est pas encore envoyé au serveur sera perdu.": "Anything not yet sent to the server will be lost.",
    "Nom de zone incorrect": "Invalid area name",
    "« {} » n'est pas sur le serveur : en jeu, /directworld exporter {}": '"{}" is not on the server: in game, /directworld export {}',
    "Le jeu Minecraft {} est introuvable sur ce PC": "Minecraft {} was not found on this computer",
    "Tout trier": "Sort all",
    "Tous les meubles à trier": "Every item to sort",
    "Essayer 1 planche": "Try 1 sheet",
    "Les {} premiers seulement": "Only the first {}",
    ", {} encore à trier": ", {} still to sort",
    "ATTENTION : {}  ·  ": "WARNING: {}  ·  ",
    "{} meubles : {} au plus par zone": "{} items: {} at most per area",
    "{} : envoi réussi": "{}: sent",
    "{} × {} × {} blocs · Paper {} · {}": "{} × {} × {} blocks · Paper {} · {}",
    "Aucun meuble": "No items",
    "Déplacer": "Move",
    "Reviens en mode Objet": "Go back to Object Mode",
    "Mesure…": "Measuring…",
    "Images : {} pixels par bloc": "Images: {} pixels per block",
    "{} zones : choisis-en une dans la case": "{} areas: choose one in the box",
    " · pack de textures introuvable sur le serveur : indique-le dans les préférences": " · resource pack not found on the server: set it in the preferences",
    " (trouvé : {})": " (found: {})",
    "{} planches": "{} sheets",
    "{} planche": "{} sheet",
    "Copier la demande": "Copy the request",
    "{} à trier": "{} to sort",
    "Trier avec Claude…": "Sort with Claude…",
    "{} à revoir": "{} to fix",
    "aucun problème": "no problems",
    "{} : {}": "{}: {}",
    "1 zone trouvée : ": "1 area found: ",
    "sans meubles": "no furniture",
    "Trier à la main": "Sort by hand",
    "Tout": "All",
    "{} par Claude": "{} by Claude",
    "{} à la main": "{} by hand",
    "La place est prise": "Something is already there",
    "zone faite avec une autre version de DirectWorld : exporte-la à nouveau": "this area was made with another version of DirectWorld: export it again",
    "Ne se pose pas au mur": "Cannot go on a wall",
    "Sort de la zone exportée": "Outside the exported area",
    "mur derrière": "wall behind it",
    "Pas de {} dans la zone exportée": "No {} in the exported area",
    "Pas de {}": "No {}",
    "ce plan est pour un autre monde ou une autre version": "this plan is for another world or another version",
    "Ne se pose pas au sol": "Cannot go on the floor",
    "Ne se pose pas au plafond": "Cannot go on the ceiling",
    "sol dessous": "floor below it",
    "plafond au-dessus": "ceiling above it",
    "DirectWorld : la zone": "DirectWorld: the area",
    "DirectWorld : déjà en place": "DirectWorld: already in place",
    "DirectWorld : à poser": "DirectWorld: to place",
    "Ce meuble n'est plus au catalogue": "This item is no longer in the catalogue",
    "rclone a répondu une erreur ({}) : {}": "rclone returned an error ({}): {}",
    "Indique le dossier « plugins » du serveur dans les préférences du module": "Set the server's \"plugins\" folder in the add-on preferences",
    "rclone est introuvable : indique-le dans les préférences du module": "rclone was not found: set its path in the add-on preferences",
    "Dossier introuvable : {}": "Folder not found: {}",
    "rclone est introuvable : installe-le (rclone.org), puis indique-le ici": "rclone was not found: install it (rclone.org), then set its path here",
    "Il manque l'adresse, l'utilisateur ou le mot de passe": "The address, user or password is missing",
    "rclone n'a pas accepté le mot de passe": "rclone did not accept the password",
    "rclone est trop ancien pour vérifier l'identité du serveur : mets-le à jour (1.75 ou plus)": "rclone is too old to check the server's identity: update it (1.75 or later)",
    "L'identité du serveur a changé : rien n'a été envoyé. Demande à ton hébergeur s'il l'a réinstallé, puis relie-le à nouveau": "The server's identity has changed: nothing was sent. Ask your host if they reinstalled it, then connect it again",
    "L'identité du serveur n'a pas pu être retenue : recommence": "The server's identity could not be saved: try again",
    "Identité du serveur : {}": "Server identity: {}",
    "Remplacer l'accès d'avant quand même": "Replace the previous access anyway",
    "Le chemin du dossier « plugins » sera à écrire à la main": 'You will have to write the path of the "plugins" folder yourself',
    "Aucun dossier « plugins » ici : l'accès d'avant est gardé. Dossiers vus : ": 'No "plugins" folder here: the previous access is kept. Folders seen: ',
    "Accepter la nouvelle identité du serveur": "Accept the server's new identity",
    "Seulement si ton hébergeur a réinstallé ou déplacé ton serveur": "Only if your host reinstalled or moved your server",
    "Connecté, mais aucun dossier « plugins ». Dossiers vus : ": 'Connected, but there is no "plugins" folder. Folders seen: ',
    "le fichier relu sur le serveur est différent : renvoie-le": "the file read back from the server is different: send it again",
    "aucun": "none",
    "Le serveur accepte la connexion mais ne répond pas : réessaie, puis demande à ton hébergeur": "The server accepts the connection but does not answer: try again, then ask your host",
    "sans détail": "no details",
    "Utilisateur ou mot de passe refusé par le serveur": "The server refused the user or password",
    "Certificat du serveur pas reconnu : écris le nom donné par l'hébergeur (pas une adresse en chiffres), ou choisis SFTP": "Server certificate not recognised: use the name given by your host (not a numeric address), or choose SFTP",
    "Ce serveur refuse le FTP simple : choisis FTPS, ou SFTP": "This server refuses plain FTP: choose FTPS, or SFTP",
    "Pas de réponse à {}, port {} : vérifie l'adresse, le port et le choix SFTP ou FTP": "No answer from {}, port {}: check the address, the port and the SFTP or FTP choice",
    "Range les meubles de DirectWorld : suis {}": "Sort the DirectWorld furniture: follow {}",
    "la réponse de Claude n'a pas la bonne forme": "Claude's answer does not have the right form",
    "{} : il faut un nombre entre {} et {}": "{}: it must be a number between {} and {}",
    "{} : il faut trois nombres": "{}: it must be three numbers",
    "{} : il faut un objet JSON": "{}: it must be a JSON object",
    "{} : « {} » n'existe pas": "{}: \"{}\" does not exist",
    "« nom » : de 1 à 40 lettres": "\"nom\": from 1 to 40 letters",
    "« categorie » : au choix {}": "\"categorie\": one of {}",
    "« matieres » : de 1 à {}": "\"matieres\": from 1 to {}",
    "« cubes » : de 1 à {}": "\"cubes\": from 1 to {}",
    "« {} » : au choix {}": "\"{}\": one of {}",
    "« {} » : réglage incorrect": "\"{}\": wrong setting",
    "« {} » : une couleur s'écrit #rrggbb": "\"{}\": a colour is written #rrggbb",
    "{} : « pas » va de 1 à 32": "{}: \"pas\" goes from 1 to 32",
    "« {} » : un dessin est une liste de lignes de même longueur, {} au plus": "\"{}\": a drawing is a list of lines of the same length, {} at most",
    "« {} » : il manque des couleurs au dessin": "\"{}\": the drawing has missing colours",
    "{} : la matière « {} » n'existe pas": "{}: the material \"{}\" does not exist",
    "Claude écrit le meuble dans un fichier de ce PC, et il se construit ici. Seulement des données, jamais de code": "Claude writes the furniture to a file on this PC, and it is built here. Only data, never code",
    "Pendant que le meuble se construit": "While the furniture is being built",
    "« {} » n'est pas le meuble construit en direct": "\"{}\" is not the furniture built live",
    "En direct": "Live",
    "En direct avec Claude": "Live with Claude",
    "Un envoi est déjà en cours": "Something is already being sent",
    "« {} » est parti. En jeu, clique « Le recevoir » dans le tchat": "\"{}\" is sent. In the game, click \"Get it\" in the chat",
    "« {} » est au catalogue, dans « {} »": "\"{}\" is in the catalogue, under \"{}\"",
    "« {} » est au catalogue du serveur : ouvre une zone pour le placer": "\"{}\" is in the server's catalogue: open an area to place it",
    "Au catalogue : {}": "In the catalogue: {}",
    "« {} » : construction arrêtée par Ctrl + Z": "\"{}\": building stopped by Ctrl + Z",
    "Allume, puis demande un meuble à Claude : il se construit ici, sous tes yeux.": "Turn it on, then ask Claude for furniture: it is built here, before your eyes.",
    "J'attends Claude. Dis-lui par exemple : « crée-moi un buffet »": "Waiting for Claude. Tell it for example: \"make me a sideboard\"",
    "Puis en jeu : clique « Le recevoir » dans le tchat. Ou tape :": "Then in the game: click \"Get it\" in the chat. Or type:",
    "En direct : allumé": "Live: on",
    "En direct : éteint": "Live: off",
    "Claude construit « {} »": "Claude is building \"{}\"",
    "Une retouche ? Dis-la à Claude.": "Want a change? Tell Claude.",
    "fichier trop gros": "file too big",
    "Meuble de Claude refusé : {}": "Claude's furniture was refused: {}",
    "{} éléments, la suite arrive": "{} parts, more coming",
    "{} éléments sur {}": "{} parts of {}",
    "Tout montrer": "Show everything",
    "« {} » est prêt": "\"{}\" is ready",
    "Reprendre": "Resume",
    "Pause": "Pause",
    "Blender est lancé avec ses réglages d'usine : ces réglages ne seront pas gardés.": "Blender was started with factory settings: these settings will not be kept.",
    "Demander avant chaque envoi": "Ask before each send",
    "Quand Claude veut envoyer un meuble, Blender te le demande d'abord": "When Claude wants to send furniture, Blender asks you first",
    "Claude veut l'envoyer en jeu. D'accord ?": "Claude wants to send it to the game. OK?",
    "Refuser": "Refuse",
    "Envoyer": "Send",
}
