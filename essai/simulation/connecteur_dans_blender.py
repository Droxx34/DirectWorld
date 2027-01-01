import os,sys;sys.dont_write_bytecode=True;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'));import bac_a_sable
import bpy,socket,threading,queue,io,contextlib,traceback
Q=queue.Queue()
def srv():
    s=socket.socket();s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);s.bind(('127.0.0.1',9876));s.listen()
    while True:
        c,_=s.accept();b=b''
        while (d:=c.recv(65536)):b+=d
        r=queue.Queue();Q.put((b.decode(),r));c.sendall(r.get().encode());c.close()
def tic():
    while not Q.empty():
        code,r=Q.get();o=io.StringIO()
        try:
            with contextlib.redirect_stdout(o): exec(code,{'__name__':'__main__','bpy':bpy})
        except Exception: o.write(traceback.format_exc())
        r.put(o.getvalue())
    return .1
threading.Thread(target=srv,daemon=True).start(); bpy.app.timers.register(tic,persistent=True)
