"""Où trouver les images du jeu sur le PC, et l'échange de fichiers avec le serveur (dossier du PC, ou rclone)."""
import glob
import os
import re
import shutil
import subprocess

from .langue import tr


def jar_du_jeu(version):
    """Le jeu de cette version, chez les launchers connus ; None s'il n'y est pas."""
    m = os.path.expanduser('~')
    bases = [os.environ.get('APPDATA') or m, m, os.path.join(m, 'Library', 'Application Support'), os.path.join(m, '.local', 'share')]
    motifs = [('.minecraft', 'versions'), ('minecraft', 'versions'), ('com.modrinth.theseus', 'meta', 'versions'), ('ModrinthApp', 'meta', 'versions'),
              ('curseforge', 'minecraft', 'Install', 'versions')]
    l = [os.path.join(b, *d, version, version + '.jar') for b in bases for d in motifs]
    l += [os.path.join(b, 'PrismLauncher', 'libraries', 'com', 'mojang', 'minecraft', version, f'minecraft-{version}-client.jar') for b in bases]
    return next((f for f in l if os.path.isfile(f)), None)


def versions_proches(version):
    """Pour le message d'erreur : les versions du jeu présentes sur le PC."""
    base = os.path.join(os.environ.get('APPDATA') or os.path.expanduser('~'), '.minecraft', 'versions', '*', '*.jar')
    return sorted(os.path.basename(f)[:-4] for f in glob.glob(base))


RETENIR = '--sftp-pin-host-key'                              # rclone 1.75 : retient l'identité du serveur à la première connexion


def trop_vieux():
    return OSError(tr("rclone est trop ancien pour vérifier l'identité du serveur : mets-le à jour (1.75 ou plus)"))


class Panne(OSError):
    """Une erreur de rclone : une ligne courte à montrer, et tout ce qu'il a dit."""

    def __init__(self, code, tout):
        lignes = tout.strip().splitlines()
        super().__init__(tr("rclone a répondu une erreur ({}) : {}", code, lignes[-1][-160:] if lignes else tr("sans détail")))
        self.tout = tout


class AutreServeur(OSError):
    """L'identité SFTP n'est plus celle retenue : serveur réinstallé, ou faux serveur entre les deux."""


class SansPlugins(OSError):
    """Connecté, mais il n'y a pas de dossier « plugins »."""


class Serveur:
    """Le dossier « plugins » du serveur : un dossier de ce PC, ou « nom:chemin » d'un rclone déjà réglé."""

    def __init__(self, rclone, distant, local):
        self.distant, self.local = distant.strip().rstrip('/\\'), local
        self.par_rclone = bool(re.match(r'[^:/\\]{2,}:', self.distant))        # « C:\ » est un dossier, « serveur:plugins » non
        self.rclone = shutil.which(rclone or 'rclone') if self.par_rclone else None

    def souci(self):
        """Pourquoi on ne peut pas joindre le serveur, ou None."""
        if not self.distant:
            return tr("Indique le dossier « plugins » du serveur dans les préférences du module")
        if self.par_rclone and not self.rclone:
            return tr("rclone est introuvable : indique-le dans les préférences du module")
        if not self.par_rclone and not os.path.isdir(self.distant):
            return tr("Dossier introuvable : {}", self.distant)
        return None

    def _lancer(self, *a):
        r = subprocess.run([self.rclone, *a], capture_output=True, timeout=300, stdin=subprocess.DEVNULL,
                           creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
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

    def retenir_identite(self):
        """Un accès SFTP fait avant la 0.8.1 ne vérifiait pas à qui il parle : rclone retient l'identité du serveur, une seule fois."""
        if not self.par_rclone or not self.rclone or self.distant.split(':')[0] != 'directworld':
            return
        r = self._regle('directworld')
        if r.get('type') == 'sftp' and not r.get('host_keys') and not r.get('known_hosts_file'):
            try:
                self._lancer('lsf', '--dirs-only', RETENIR, 'directworld:')
            except Panne as ex:
                if 'unknown flag' in ex.tout:
                    raise trop_vieux() from None
                raise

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


def relier(rclone, nom, genre, hote, port, utilisateur, mot_de_passe, nouvelle_identite=False):
    """Règle l'accès rclone « nom » et cherche le dossier des plugins ; rend « nom:chemin ». Le mot de passe ne passe que par rclone,
    qui le garde brouillé dans son propre fichier ; il n'est écrit nulle part ailleurs. Essayé d'abord sous un nom provisoire : un accès
    qui marchait n'est remplacé qu'une fois la connexion réussie.
    SFTP : l'identité du serveur est retenue ; si elle change, le mot de passe ne part pas, sauf « nouvelle_identite »."""
    exe = shutil.which(rclone or 'rclone')
    if not exe:
        raise OSError(tr("rclone est introuvable : installe-le (rclone.org), puis indique-le ici"))
    hote, port = re.sub(r'^\w+://', '', hote.strip()).strip('/'), str(port)
    if ':' in hote:                                          # « adresse:port », comme l'écrivent les hébergeurs
        hote, port = hote.rsplit(':', 1)
    if not re.fullmatch(r'[\w.-]+', hote) or not port.isdigit() or not utilisateur.strip() or not mot_de_passe:
        raise OSError(tr("Il manque l'adresse, l'utilisateur ou le mot de passe"))
    try:
        return _relier(exe, nom, genre, hote, port, utilisateur.strip(), mot_de_passe, nouvelle_identite)
    except (SansPlugins, AutreServeur):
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
        if any(m in t for m in ('refused', 'no such host', 'timeout', 'timed out', 'unreachable', 'eof', 'handshake', 'lookup')):
            raise OSError(tr("Pas de réponse à {}, port {} : vérifie l'adresse, le port et le choix SFTP ou FTP", hote, port)) from None
        raise


def _relier(exe, nom, genre, hote, port, utilisateur, mot_de_passe, nouvelle_identite):
    s, essai = Serveur(exe, nom + ':', ''), nom + '_essai'
    s.rclone = exe
    r = subprocess.run([exe, 'obscure', '-'], input=mot_de_passe.encode(), capture_output=True, timeout=30, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    if r.returncode:
        raise OSError(tr("rclone n'a pas accepté le mot de passe"))
    reglages = ('sftp' if genre == 'SFTP' else 'ftp', 'host', hote, 'port', port, 'user', utilisateur,
                'pass', r.stdout.decode().strip(), *{'SFTP': ('set_modtime', 'false'), 'FTPS': ('explicit_tls', 'true')}.get(genre, ()), '--no-obscure')
    sftp, cle = genre == 'SFTP', ''
    if sftp and not nouvelle_identite and nom + ':' in s._lancer('listremotes').decode('utf-8').split():
        avant = s._regle(nom)
        if (avant.get('type'), avant.get('host'), avant.get('port', '22')) == ('sftp', hote, port):
            cle = avant.get('host_keys', '')
    try:
        s._lancer('config', 'create', essai, *reglages, *(('host_keys', cle) if cle else ()))
        vus, chemin = _plugins(s, essai, *((RETENIR,) if sftp and not cle else ()))
        if sftp:
            cle = s._regle(essai).get('host_keys')
            if not cle:
                raise OSError(tr("L'identité du serveur n'a pas pu être retenue : recommence"))
            reglages += ('host_keys', cle)
        s._lancer('config', 'delete', nom)                   # sinon rclone mélangerait les anciens réglages aux nouveaux
        s._lancer('config', 'create', nom, *reglages)
    finally:
        s._lancer('config', 'delete', essai)
    if chemin is None:
        raise SansPlugins(tr("Connecté, mais aucun dossier « plugins ». Dossiers vus : ") + (', '.join(vus[:8]) or tr("aucun")))
    return f'{nom}:{chemin}'


def _plugins(s, nom, *d_abord):
    """(dossiers vus, chemin du dossier « plugins » ou None)"""
    vite = ('--contimeout', '15s', '--timeout', '30s', '--retries', '1', '--low-level-retries', '2')
    vus = [n.rstrip('/') for n in s._lancer('lsf', '--dirs-only', *d_abord, *vite, nom + ':').decode('utf-8').split('\n') if n]
    if 'plugins' in vus:
        return vus, 'plugins'
    for d in vus[:12]:                                       # « serveur1/plugins », « home/minecraft/plugins »…
        if 'plugins/' in s._lancer('lsf', '--dirs-only', *vite, f'{nom}:{d}').decode('utf-8').split('\n'):
            return vus, f'{d}/plugins'
    return vus, None
