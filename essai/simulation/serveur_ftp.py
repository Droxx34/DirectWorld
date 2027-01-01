# python serveur_ftp.py ftp|tls <port> <dossier> [certificat.pem] (pyftpdlib, pyopenssl) : faux hébergeur pour essayer sources.relier
import sys
from pyftpdlib.authorizers import DummyAuthorizer
from pyftpdlib.handlers import FTPHandler,TLS_FTPHandler
from pyftpdlib.servers import FTPServer
a=DummyAuthorizer(); a.add_user('joueur.ab12','m"ot de$passe é',sys.argv[3],perm='elradfmwMT')
H=TLS_FTPHandler if sys.argv[1]=='tls' else FTPHandler
H.authorizer=a
if sys.argv[1]=='tls': H.certfile=sys.argv[4]; H.tls_control_required=True; H.tls_data_required=True
FTPServer(('127.0.0.1',int(sys.argv[2])),H).serve_forever()
