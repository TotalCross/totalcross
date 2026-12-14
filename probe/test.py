# Copyright (C) 2026 Amalgam Solucoes em TI Ltda
#
# SPDX-License-Identifier: LGPL-2.1-only

import os,sys,subprocess,time
from pathlib import Path
home=Path(os.environ['TOTALCROSS3_HOME']).resolve()
cp=os.pathsep.join(map(str,[home/'dist/totalcross-sdk.jar',home/'dist/libs/*']))
subprocess.run(['javac','-proc:none','-source','8','-target','8','-cp',cp,'GradientProbe.java','Check.java'],check=True)
java=subprocess.check_output(['java','-cp','.'+os.pathsep+cp,'Check'],text=True)
system={'win32':'win32','darwin':'macos','linux':'linux'}[sys.platform]
subprocess.run(['java','-cp',cp,'tc.Deploy','GradientProbe.class','-'+system,'/n','GradientProbe'],check=True)
root=(Path('install')/system).resolve()
exe=root/('GradientProbe.exe' if os.name=='nt' else 'GradientProbe')
exe.chmod(0o755)
marker=root/'result.txt'
env=dict(os.environ,LD_LIBRARY_PATH=str(root),SDL_AUDIODRIVER='dummy',LIBGL_ALWAYS_SOFTWARE='1')
with subprocess.Popen([exe],cwd=root,env=env) as p:
    try:
        for i in range(160):
            if marker.exists() and marker.stat().st_size: break
            if p.poll() is not None:break
            time.sleep(.25)
        native=marker.read_text()
    finally:
        if p.poll() is None:
            p.terminate()
            try:p.wait(4)
            except subprocess.TimeoutExpired:p.kill()
for label,raw in [('JVM',java),('TCVM',native)]:
    rows=[r.split() for r in raw.splitlines() if len(r.split())==8 and r.split()[1].isdigit()]
    assert len(rows)==128,len(rows)
    errors=[]
    checked=0
    for r in rows:
        k=r[0]
        print(label,*r)
        if k in ('twice','sameStroke','overBlue','partialClear','bandOverlap'):continue
        a,l,m,h=map(int,r[1:5])
        checked+=1
        if a!=m:errors.append(r)
        if k in ('stroke','line','pixel','adjacent') and (l!=0 or h!=(a if k=='adjacent' else 0)):errors.append(r)
    print('ALPHA',label,checked,'failures',errors)
    assert not errors
