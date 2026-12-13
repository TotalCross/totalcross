# Copyright (C) 2026 Amalgam Solucoes em TI Ltda
# SPDX-License-Identifier: LGPL-2.1-only
import os, re, shutil, subprocess, sys, time
from pathlib import Path
system='win32' if os.name=='nt' else 'linux'
exe_name='BadAppleTC.exe' if os.name=='nt' else 'BadAppleTC'
versions = ['6.1.1','7.3.0']
if sys.argv[1]=='build':
    assert os.environ.get('TOTALCROSS_ACTIVATION_KEY')
    frames=list(Path('input/src/main/resources/data').glob('out (*.txt'))
    assert len(frames)==6569,len(frames)
    for f in frames:
        b=f.read_bytes()
        if b'\r' in b:f.write_bytes(b.replace(b'\r\n',b'\n'))
    for v in versions:
        base=Path(v)
        shutil.copytree('input/src',base/'src')
        pom=Path('../pom.xml').read_text().replace('ReleaseProbe','BadAppleTC').replace('7.3.0',v)
        pom=re.sub(r'<platforms>.*?</platforms>',f'<platforms><platform>-{system}</platform></platforms>',pom,flags=re.S)
        (base/'pom.xml').write_text(pom)
        for attempt in range(3):
            p=subprocess.run([shutil.which('mvn'),'-B','-ntp','package'],cwd=base,capture_output=True,text=True)
            if p.returncode==0 or 'status code: 429' not in p.stdout: break
            time.sleep(15)
        print('BUILD',v,p.returncode,flush=True)
        if p.returncode:
            for l in [l for l in (p.stdout+p.stderr).splitlines() if re.search('ERROR|Exception|Caused by|not found',l)][:10]:
                if '/r ' not in l and 'activation' not in l.lower():
                    print(re.sub('[0-9A-Fa-f]{24,}','[redacted]',l[:260]))
    sys.exit(0)
valid=[]
sizes=set()
for v in versions:
    if (Path(v)/'target/install'/system/exe_name).is_file():valid.append(v)
    else: print('MISSING',v, [f.name for f in (Path(v)/'target/install'/system).glob('*')][:25])
print('AVAILABLE', valid)
for v in valid+valid[::-1]+valid:
    if v not in valid:continue
    folder=(Path(v)/'target/install'/system).resolve()
    exe=folder/exe_name
    exe.chmod(0o755)
    marker=folder/'frames.csv'
    marker.unlink(missing_ok=True)
    env=dict(os.environ,LD_LIBRARY_PATH=str(folder),SDL_AUDIODRIVER="dummy",LIBGL_ALWAYS_SOFTWARE='1')
    if system=='linux':env.update(TC_WIDTH='848',TC_HEIGHT='480')
    with open(folder/'run.log','wb') as log,subprocess.Popen([exe],env=env,cwd=folder,stdout=log,stderr=log) as p:
        try:
            for n in range(300):
                if marker.exists() and marker.stat().st_size:break
                if p.poll() is not None:break
                time.sleep(.15)
            issue=folder/'problem.txt'
            if issue.exists():print('FRAME ERROR',issue.read_text()[:120])
            if not marker.exists():
                print('NO RESULT',v,p.poll())
                print('PROGRESS', [x.name for x in folder.glob('step*.txt')])
                for l in (folder/'run.log').read_text(errors='ignore').splitlines()[-10:]:
                    print(re.sub('[0-9A-Fa-f]{24,}','[redacted]',l[:170]))
                valid.remove(v) if v in valid else None
                continue
            row=list(map(int,marker.read_text().split(',')))
            print('PAINTS',v,row)
            sizes.add(tuple(row[4:6]))
            if not (row[0]==360 and row[1]>0 and row[3]==0 and row[-1]==481):
                valid.remove(v)
        finally:
            if p.poll() is None:
                p.terminate()
                try:p.wait(4)
                except subprocess.TimeoutExpired:p.kill()
assert len(valid)==2 and len(sizes)==1, sizes
