"""L'échange de fichiers avec le serveur (dossier du PC, ou rclone)."""
import base64
import hashlib
import os
import re
import shutil
import subprocess

from .langue import tr


# rclone lance une commande à la connexion pour deviner le shell ; certains hébergeurs l'acceptent et n'y répondent jamais, et tout reste bloqué.
# Lister, lire et envoyer s'en passent. Donné à chaque appel : les accès réglés avant la 0.10.4 marchent ainsi sans rien refaire.
SANS_SHELL = {'RCLONE_SFTP_SHELL_TYPE': 'none'}
VITE = ('--contimeout', '15s', '--timeout', '30s', '--retries', '1', '--low-level-retries', '2')        # pour une simple liste
RETENIR = '--sftp-pin-host-key'                              # rclone 1.75 : retient l'identité du serveur à la première connexion


def trop_vieux():
    return OSError(tr("rclone est trop ancien pour vérifier l'identité du serveur : mets-le à jour (1.75 ou plus)"))


def empreintes(cles):
    """« ssh-ed25519 AAAA… » de rclone, en « SHA256:… » comme ssh."""
    return ', '.join('SHA256:' + base64.b64encode(hashlib.sha256(base64.b64decode(c.split()[-1])).digest()).decode().rstrip('=')
                     for c in cles.replace('"', '').split(',') if c.strip())


NOTRE = re.compile(r'directworld(-[a-z0-9-]+)?')          # les accès rclone créés par « Ajouter un serveur »


class Panne(OSError):
    """Une erreur de rclone : une ligne courte à montrer, et tout ce qu'il a dit."""

    def __init__(self, code, tout):
        lignes = tout.strip().splitlines()
        super().__init__(tr("rclone a répondu une erreur ({}) : {}", code, lignes[-1][-160:] if lignes else tr("sans détail")))
        self.tout = tout


class AutreServeur(OSError):
    """L'identité SFTP n'est plus celle retenue : serveur réinstallé, ou faux serveur entre les deux."""


class Muet(OSError):
    """Le serveur accepte la connexion, puis ne répond plus."""


class SansPlugins(OSError):
    """Connecté, mais il n'y a pas de dossier « plugins »."""


def a_distance(distant):
    """« serveur:plugins » est un accès rclone ; « C:\\ » est un dossier."""
    return bool(re.match(r'[^:/\\]{2,}:', distant))


def dossier_plugins(chemin):
    """Le dossier « plugins » d'un serveur de ce PC, que la personne ait donné celui-là ou celui du serveur."""
    chemin = os.path.expanduser(chemin.strip().strip('"').strip())
    if os.path.isdir(os.path.join(chemin, 'plugins')) and chemin:
        return os.path.join(chemin, 'plugins')
    if not chemin or not os.path.isdir(chemin):
        raise OSError(tr("Dossier introuvable : {}", chemin))
    if os.path.basename(os.path.normpath(chemin)).lower() != 'plugins':
        raise OSError(tr("Pas de dossier « plugins » dans {}", chemin))
    return chemin


class Serveur:
    """Le dossier « plugins » du serveur : un dossier de ce PC, ou « nom:chemin » d'un rclone déjà réglé."""

    def __init__(self, rclone, distant, local):
        self.distant, self.local = distant.strip().rstrip('/\\'), local
        self.par_rclone = a_distance(self.distant)
        self.rclone = shutil.which(rclone or 'rclone') if self.par_rclone else None

    def souci(self):
        """Pourquoi on ne peut pas joindre le serveur, ou None."""
        if not self.distant:
            return tr("Ajoute d'abord ton serveur, en haut du panneau")
        if self.par_rclone and not self.rclone:
            return tr("rclone est introuvable : indique-le dans les préférences du module")
        if not self.par_rclone and not os.path.isdir(self.distant):
            return tr("Dossier introuvable : {}", self.distant)
        return None

    def _lancer(self, *a):
        if a[0] == 'lsf':
            a += VITE
        try:
            r = subprocess.run([self.rclone, *a], capture_output=True, timeout=90 if a[0] == 'lsf' else 300, stdin=subprocess.DEVNULL,
                               env={**os.environ, **SANS_SHELL}, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        except subprocess.TimeoutExpired:
            raise Muet(tr("Le serveur accepte la connexion mais ne répond pas : réessaie, puis demande à ton hébergeur")) from None
        if r.returncode:
            tout = r.stderr.decode('utf-8', 'replace')
            if 'host key mismatch' in tout or 'no key is pinned' in tout:
                raise AutreServeur(tr("L'identité du serveur a changé : rien n'a été envoyé. Demande à ton hébergeur s'il l'a réinstallé, puis relie-le à nouveau"))
            raise Panne(r.returncode, tout)
        return r.stdout

    def _regle(self, nom):
        """Les réglages de l'accès « nom », sans le mot de passe ; à ne jamais montrer."""
        l = self._lancer('config', 'show', nom).decode('utf-8', 'replace').splitlines()
        return {k.strip(): v.strip() for k, v in (x.split('=', 1) for x in l if '=' in x) if k.strip() != 'pass'}

    def empreinte(self):
        """L'identité du serveur retenue par rclone, ou ''. Un accès SFTP fait avant la 0.8.1 n'en avait pas : elle est retenue ici, une seule fois."""
        if not self.par_rclone or not self.rclone or not NOTRE.fullmatch(self.distant.split(':')[0]):
            return ''
        nom = self.distant.split(':')[0]
        r = self._regle(nom)
        if r.get('type') == 'sftp' and not r.get('host_keys') and not r.get('known_hosts_file'):
            try:
                self._lancer('lsf', '--dirs-only', RETENIR, nom + ':')
            except Panne as ex:
                if 'unknown flag' in ex.tout:
                    raise trop_vieux() from None
                raise
            r = self._regle(nom)
        return empreintes(r.get('host_keys', ''))

    def oublier(self, nom):
        """Efface l'accès rclone fait ici. Un accès que la personne avait déjà, sous un autre nom, n'est jamais touché."""
        if self.par_rclone and self.rclone and NOTRE.fullmatch(nom) and self.distant.split(':')[0] == nom:
            self._lancer('config', 'delete', nom)

    def _noms(self, sorte, chemin):
        return [n for n in self._lancer('lsf', sorte, chemin).decode('utf-8').split('\n') if n]

    def liste(self, quoi):
        """Les fichiers de DirectWorld/<quoi>. Le dossier n'existe qu'après le premier export, et certains serveurs répondent
        alors comme pour une panne : on cherche s'il manque, en remontant."""
        if not self.par_rclone:
            d = os.path.join(self.distant, 'DirectWorld', quoi)
            return os.listdir(d) if os.path.isdir(d) else []
        d = f'{self.distant}/DirectWorld'
        try:
            return self._noms('--files-only', f'{d}/{quoi}')
        except (Muet, AutreServeur):
            raise
        except OSError:
            for parent, enfant in ((self.distant, 'DirectWorld'), (d, quoi)):
                if enfant + '/' not in self._noms('--dirs-only', parent):
                    return []
            raise

    def prendre(self, chemin, ici):
        """Copie un fichier du serveur, s'il a changé (taille et date)."""
        os.makedirs(os.path.dirname(ici), exist_ok=True)
        if self.par_rclone:
            self._lancer('copyto', f'{self.distant}/{chemin}', ici)
            return
        la = os.path.join(self.distant, *chemin.split('/'))
        a = os.stat(la)
        if not os.path.isfile(ici) or (os.path.getsize(ici), int(os.path.getmtime(ici))) != (a.st_size, int(a.st_mtime)):
            shutil.copy2(la, ici)

    def arrivages(self, ici):
        """Copie DirectWorld/catalogue : les meubles ajoutés au serveur depuis Blender. Ceux qu'on en a retirés partent aussi d'ici."""
        la = {n for n in self.liste('catalogue') if re.fullmatch(r'[a-z0-9_-]+\.zip', n)}
        os.makedirs(ici, exist_ok=True)
        for n in os.listdir(ici):
            if n.endswith('.zip') and n not in la:
                os.remove(os.path.join(ici, n))
        if la and self.par_rclone:
            self._lancer('copy', '--include', '*.zip', f'{self.distant}/DirectWorld/catalogue', ici)
        elif la:
            for n in la:
                self.prendre(f'DirectWorld/catalogue/{n}', os.path.join(ici, n))

    def arrivage(self, id_, ici):
        """Un seul, même si sa taille n'a pas changé. Une erreur si le serveur ne l'a pas encore."""
        os.makedirs(ici, exist_ok=True)
        if self.par_rclone:
            self._lancer('copyto', '--ignore-times', f'{self.distant}/DirectWorld/catalogue/{id_}.zip', os.path.join(ici, id_ + '.zip'))
        else:
            self.prendre(f'DirectWorld/catalogue/{id_}.zip', os.path.join(ici, id_ + '.zip'))

    def envoyer(self, ici, chemin):
        """Envoie, puis relit sur le serveur. « --inplace » : certains SFTP refusent de renommer par-dessus un fichier."""
        with open(ici, 'rb') as f:
            voulu = f.read()
        if not self.par_rclone:
            la = os.path.join(self.distant, *chemin.split('/'))
            os.makedirs(os.path.dirname(la), exist_ok=True)
            shutil.copyfile(ici, la)
            with open(la, 'rb') as f:
                lu = f.read()
        else:
            try:
                self._copier(ici, chemin)
            except OSError:                                  # certains FTP refusent un dossier qui n'existe pas encore
                self._lancer('mkdir', f'{self.distant}/{chemin.rsplit("/", 1)[0]}')
                self._copier(ici, chemin)
            lu = self._lancer('cat', f'{self.distant}/{chemin}')
        if lu != voulu:
            raise OSError(tr("le fichier relu sur le serveur est différent : renvoie-le"))

    def _copier(self, ici, chemin):
        try:
            self._lancer('copyto', '--ignore-times', '--inplace', ici, f'{self.distant}/{chemin}')
        except Panne as ex:
            if 'unknown flag' not in ex.tout:
                raise
            self._lancer('copyto', '--ignore-times', ici, f'{self.distant}/{chemin}')                    # rclone d'avant 1.63


def relier(rclone, nom, genre, hote, port, utilisateur, mot_de_passe, nouvelle_identite=False, garder=False):
    """Règle l'accès rclone « nom » et cherche le dossier des plugins ; rend (« nom:chemin », empreinte). Le mot de passe ne passe que par rclone,
    qui le garde brouillé dans son propre fichier ; il n'est écrit nulle part ailleurs. Essayé d'abord sous un nom provisoire : un accès
    qui marchait n'est remplacé qu'une fois la connexion réussie.
    SFTP : l'identité du serveur est retenue ; si elle change, le mot de passe ne part pas, sauf « nouvelle_identite ».
    « garder » : sans dossier « plugins », l'accès d'avant reste en place."""
    exe = shutil.which(rclone or 'rclone')
    if not exe:
        raise OSError(tr("rclone est introuvable : installe-le (rclone.org), puis indique-le ici"))
    hote, port = re.sub(r'^\w+://', '', hote.strip()).strip('/'), str(port)
    if ':' in hote:                                          # « adresse:port », comme l'écrivent les hébergeurs
        hote, port = hote.rsplit(':', 1)
    if not re.fullmatch(r'[\w.-]+', hote) or not port.isdigit() or not utilisateur.strip() or not mot_de_passe:
        raise OSError(tr("Il manque l'adresse, l'utilisateur ou le mot de passe"))
    try:
        return _relier(exe, nom, genre, hote, port, utilisateur.strip(), mot_de_passe, nouvelle_identite, garder)
    except (SansPlugins, AutreServeur, Muet):
        raise
    except (OSError, subprocess.TimeoutExpired) as ex:
        t = getattr(ex, 'tout', str(ex)).lower()
        if 'unknown flag' in t:
            raise trop_vieux() from None
        if any(m in t for m in ('unable to authenticate', '530 ', 'login', 'not logged')):
            raise OSError(tr("Utilisateur ou mot de passe refusé par le serveur")) from None
        if 'x509' in t or 'certificate' in t:
            raise OSError(tr("Certificat du serveur pas reconnu : écris le nom donné par l'hébergeur (pas une adresse en chiffres), ou choisis SFTP")) from None
        if 'tls required' in t or 'ssl required' in t or 'must use' in t and 'tls' in t:
            raise OSError(tr("Ce serveur refuse le FTP simple : choisis FTPS, ou SFTP")) from None
        # Windows traduit la fin du message (« Aucune connexion… ») : « dial tcp » et « connectex » restent
        if any(m in t for m in ('refused', 'no such host', 'timeout', 'timed out', 'unreachable', 'eof', 'handshake', 'lookup', 'dial tcp', 'connectex', "couldn't connect")):
            raise OSError(tr("Pas de réponse à {}, port {} : vérifie l'adresse, le port et le choix SFTP ou FTP", hote, port)) from None
        raise


def _relier(exe, nom, genre, hote, port, utilisateur, mot_de_passe, nouvelle_identite, garder):
    s, essai = Serveur(exe, nom + ':', ''), nom + '_essai'
    s.rclone = exe
    r = subprocess.run([exe, 'obscure', '-'], input=mot_de_passe.encode(), capture_output=True, timeout=30, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    if r.returncode:
        raise OSError(tr("rclone n'a pas accepté le mot de passe"))
    # « nom=valeur », car un mot de passe brouillé peut commencer par un tiret, et rclone le prendrait pour une option
    reglages = ('sftp' if genre == 'SFTP' else 'ftp', 'host=' + hote, 'port=' + port, 'user=' + utilisateur, 'pass=' + r.stdout.decode().strip(),
                *{'SFTP': ('set_modtime=false', 'shell_type=none'), 'FTPS': ('explicit_tls=true',)}.get(genre, ()), '--no-obscure')
    sftp, cle = genre == 'SFTP', ''
    if sftp and not nouvelle_identite and nom + ':' in s._lancer('listremotes').decode('utf-8').split():
        avant = s._regle(nom)
        if (avant.get('type'), avant.get('host'), avant.get('port', '22')) == ('sftp', hote, port):
            cle = avant.get('host_keys', '')
    try:
        s._lancer('config', 'create', essai, *reglages, *(('host_keys=' + cle,) if cle else ()))
        vus, chemin = _plugins(s, essai, *((RETENIR,) if sftp and not cle else ()))
        vus = ', '.join(vus[:8]) or tr("aucun")
        if chemin is None and garder:
            raise SansPlugins(tr("Aucun dossier « plugins » ici : rien n'est changé. Dossiers vus : ") + vus)
        if sftp:
            cle = s._regle(essai).get('host_keys')
            if not cle:
                raise OSError(tr("L'identité du serveur n'a pas pu être retenue : recommence"))
            reglages += ('host_keys=' + cle,)
        s._lancer('config', 'delete', nom)                   # sinon rclone mélangerait les anciens réglages aux nouveaux
        s._lancer('config', 'create', nom, *reglages)
    finally:
        s._lancer('config', 'delete', essai)
    if chemin is None:
        raise SansPlugins(tr("Connecté, mais aucun dossier « plugins ». Dossiers vus : ") + vus)
    return f'{nom}:{chemin}', empreintes(cle)


def _plugins(s, nom, *d_abord):
    """(dossiers vus, chemin du dossier « plugins » ou None)"""
    vus = [n.rstrip('/') for n in s._lancer('lsf', '--dirs-only', *d_abord, nom + ':').decode('utf-8').split('\n') if n]
    if 'plugins' in vus:
        return vus, 'plugins'
    for d in vus[:12]:                                       # « serveur1/plugins », « home/minecraft/plugins »…
        if 'plugins/' in s._lancer('lsf', '--dirs-only', f'{nom}:{d}').decode('utf-8').split('\n'):
            return vus, f'{d}/plugins'
    return vus, None
