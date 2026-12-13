# Copyright (C) 2026 Amalgam Solucoes em TI Ltda
#
# SPDX-License-Identifier: LGPL-2.1-only

"""Run in a clean project after mvn package. Verify artifacts and run the local desktop binary."""
from pathlib import Path
import os, sys, time, subprocess, zipfile, hashlib
def find(platform, pattern):
    files=[p for p in Path('.').rglob(pattern) if p.parent.name==platform and p.is_file() and p.stat().st_size]
    if len(files)!=1:raise RuntimeError(f'{platform}: expected one {pattern}, found {len(files)}')
    p=files[0].resolve()
    print(platform,p.name,p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest(),flush=True)
    return p
def verify():
    for system,mask,member in [('android','*.apk','AndroidManifest.xml'),('ios','*.ipa','Info.plist')]:
        with zipfile.ZipFile(find(system,mask)) as z:
            if z.testzip() or not any(n.endswith(member) for n in z.namelist()):raise ValueError(system)
    find('android','*.aab')
    for platform in ['linux','linux_arm','linux_arm64','macos','win32']:
        find(platform,'ReleaseProbe.tcz')
        find(platform,{'macos':'libtcvm.dylib','win32':'tcvm.dll'}.get(platform,'libtcvm.so'))
    files={s:find(s,'ReleaseProbe'+('.exe' if s=='win32' else '')) for s in ['linux','linux_arm','linux_arm64','macos','win32']}
    exe=files[{'linux':'linux','darwin':'macos','win32':'win32'}[sys.platform]]
    if os.name!='nt':exe.chmod(0o755)
    env=os.environ.copy()
    env.pop('TOTALCROSS_ACTIVATION_KEY',None)
    if sys.platform=='linux': env['LD_LIBRARY_PATH']=str(exe.parent)+':'+env.get('LD_LIBRARY_PATH','')
    with subprocess.Popen([str(exe)],cwd=exe.parent,env=env) as proc:
        try:
            for _ in range(40):
                time.sleep(.25)
                if proc.poll() is not None:raise RuntimeError(f'Exited early: {proc.returncode}')
            print('Process alive for 10 seconds. Window visibility requires separate confirmation.')
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:proc.wait(5)
                except subprocess.TimeoutExpired:proc.kill()
if __name__=='__main__':verify()
