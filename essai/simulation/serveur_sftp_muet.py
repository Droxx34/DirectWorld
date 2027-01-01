"""Un faux hébergeur SFTP qui accepte une commande et n'y répond jamais (vu chez un hébergeur, bannière « SSH-2.0-Go »).
Il faut paramiko. python serveur_sftp_muet.py <dossier> <port> [muet|refuse] ; utilisateur et mot de passe : essai / essai.
« muet » : la commande est acceptée, puis plus rien. « refuse » : elle est refusée, comme le font la plupart des hébergeurs."""
import os
import socket
import sys
import threading

import paramiko
from paramiko.sftp import SFTP_NO_SUCH_FILE

RACINE, PORT, GENRE = os.path.realpath(sys.argv[1]), int(sys.argv[2]), (sys.argv[3:] or ['muet'])[0]
CLE = os.path.join(os.path.dirname(RACINE), 'cle_sftp_essai')
if not os.path.exists(CLE):
    paramiko.RSAKey.generate(2048).write_private_key_file(CLE)


def erreur(f):
    def g(*a):
        try:
            return f(*a)
        except OSError as e:
            return paramiko.SFTPServer.convert_errno(e.errno) if e.errno else SFTP_NO_SUCH_FILE
    return g


class Poignee(paramiko.SFTPHandle):
    def stat(self):
        return paramiko.SFTPAttributes.from_stat(os.fstat(self.readfile.fileno()))


class Fichiers(paramiko.SFTPServerInterface):
    def la(self, p):
        return RACINE + self.canonicalize(p)

    @erreur
    def list_folder(self, p):
        return [paramiko.SFTPAttributes.from_stat(os.stat(os.path.join(self.la(p), n)), n) for n in os.listdir(self.la(p))]

    @erreur
    def stat(self, p):
        return paramiko.SFTPAttributes.from_stat(os.stat(self.la(p)))

    lstat = stat

    @erreur
    def open(self, p, drapeaux, attr):
        fd = os.open(self.la(p), drapeaux, 0o644)
        mode = 'r+b' if drapeaux & (os.O_WRONLY | os.O_RDWR) == os.O_RDWR else 'wb' if drapeaux & os.O_WRONLY else 'rb'
        h = Poignee(drapeaux)
        h.readfile = h.writefile = os.fdopen(fd, mode)
        return h

    @erreur
    def remove(self, p):
        os.remove(self.la(p))
        return paramiko.SFTP_OK

    @erreur
    def rename(self, a, b):
        os.rename(self.la(a), self.la(b))
        return paramiko.SFTP_OK

    posix_rename = rename

    @erreur
    def mkdir(self, p, attr):
        os.mkdir(self.la(p))
        return paramiko.SFTP_OK

    def chattr(self, p, attr):
        return paramiko.SFTP_OK


class Hote(paramiko.ServerInterface):
    def check_auth_password(self, u, m):
        return paramiko.AUTH_SUCCESSFUL if (u, m) == ('essai', 'essai') else paramiko.AUTH_FAILED

    def get_allowed_auths(self, u):
        return 'password'

    def check_channel_request(self, genre, n):
        return paramiko.OPEN_SUCCEEDED

    def check_channel_exec_request(self, canal, commande):
        print('commande', commande.decode(errors='replace')[:60], flush=True)
        return GENRE == 'muet'


def servir(s):
    t = paramiko.Transport(s)
    t.local_version = 'SSH-2.0-Go'
    t.add_server_key(paramiko.RSAKey(filename=CLE))
    t.set_subsystem_handler('sftp', paramiko.SFTPServer, Fichiers)
    try:
        t.start_server(server=Hote())
        canaux = []                                          # gardés : paramiko ferme un canal que plus personne ne tient
        while t.is_active():
            canaux.append(t.accept(1))
    except (paramiko.SSHException, EOFError, OSError):
        pass


e = socket.create_server(('127.0.0.1', PORT))
print('prêt', flush=True)
while True:
    threading.Thread(target=servir, args=(e.accept()[0],), daemon=True).start()
