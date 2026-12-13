# Copyright (C) 2026 Amalgam Solucoes em TI Ltda
#
# SPDX-License-Identifier: LGPL-2.1-only
import os,sys,subprocess,time,hashlib
from pathlib import Path
home=Path(os.environ['TOTALCROSS3_HOME']).resolve()
jar=home/'dist/totalcross-sdk.jar'
if not jar.exists():
    jar,=[p for p in (home/'dist').glob('totalcross-sdk-*.jar') if not p.name.endswith(('-sources.jar','-javadoc.jar'))]
print("SDK",jar.name,hashlib.sha256(jar.read_bytes()).hexdigest(),flush=True)
cp=os.pathsep.join(map(str,[jar,home/'dist/libs/*']))
subprocess.run(['javac','-proc:none','-source','8','-target','8','-cp',cp,'GradientProbe.java','Check.java'],check=True)
java=subprocess.check_output(['java','-cp','.'+os.pathsep+cp,'Check'],text=True)
def verify(text,kind):
    rows=[l.split() for l in text.splitlines() if len(l.split())==6 and l.split()[1].isdigit()]
    assert len(rows)==36,len(rows)
    for r in rows: print(kind,*r)
    mismatch=[r for r in rows if r[1]!=r[2]]
    print('MISMATCH',kind,len(mismatch),flush=True)
    return rows
sim=verify(java,'JVM')
system={'win32':'win32','darwin':'macos','linux':'linux'}[sys.platform]
subprocess.run(['java','-cp',cp,'tc.Deploy','GradientProbe.class','-'+system,'/n','GradientProbe'],check=True)
root=(Path('install')/system).resolve()
exe=root/('GradientProbe.exe' if os.name=='nt' else 'GradientProbe')
exe.chmod(0o755)
marker=root/'result.txt'
marker.unlink(missing_ok=True)
env=dict(os.environ,LD_LIBRARY_PATH=str(root),SDL_AUDIODRIVER='dummy',LIBGL_ALWAYS_SOFTWARE='1')
with subprocess.Popen([exe],cwd=root,env=env) as p:
    try:
        for i in range(160):
            if marker.exists() and marker.stat().st_size: break
            if p.poll() is not None:break
            time.sleep(.25)
        native=verify(marker.read_text(),'TCVM')
    finally:
        if p.poll() is None:
            p.terminate()
            try:p.wait(4)
            except subprocess.TimeoutExpired:p.kill()
if 'fixed' in sys.argv:
    assert all(a==b for _,a,b,*_ in sim)
    for kind, rows in [('JVM',sim),('TCVM',native)]:
        named=[r for r in rows if r[0] not in ('solid','shadeV','shadeH','cylindric')]
        assert len(named)==24
        assert all(a==b for _,a,b,*_ in named),named
        assert all(sum(map(int,rgb))>0 for _,a,b,*rgb in named if a=='255')
        print('NAMED_GRADIENTS VERIFIED',kind,len(named))
