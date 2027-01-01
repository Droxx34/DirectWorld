import socket,sys
s=socket.create_connection(('127.0.0.1',9876),60);s.settimeout(60);s.sendall(sys.stdin.read().encode());s.shutdown(1);o=b''
while (d:=s.recv(65536)):o+=d
print(o.decode())
