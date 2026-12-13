# Copyright (C) 2026 Amalgam Solucoes em TI Ltda
#
# SPDX-License-Identifier: LGPL-2.1-only

"""Build public sample sources from pinned revisions in isolated directories."""
import os, re, shutil, subprocess, tempfile, xml.etree.ElementTree as ET, zipfile
from pathlib import Path
root=Path(__file__).resolve().parent
revisions={'embedded-samples':'d1eecd891013781bb17af05a0333cd3e1931da20',
           'material-templates':'0abd6eb7806366b1f20128160ec3a9f75851d63e',
           'BadApple':'38556a9c24ffd7dd434390b37a38542af749de2a'}
def prepare(src,dest):
    pom=ET.parse(src/'pom.xml')
    name=pom.findtext('{*}artifactId')
    if not re.fullmatch('[A-Za-z0-9_-]+',name):raise ValueError(name)
    if any(p.is_symlink() for p in (src/'src').rglob('*')):raise ValueError('symlink')
    shutil.copytree(src/'src/main',dest/'src/main')
    for f in dest.rglob('*.java'):
        s=f.read_text()
        s=re.sub(r'(?i)(?<![0-9a-z])[a-f0-9]{24}(?![0-9a-z])','',s)
        if f.name=='BadAppleTC.java':s=s.replace(r'temp.split("\s")','temp.split(" ")')
        if f.name=='HTTPConnection.java' and 'new SSLSocketFactory()' in s:
            s=s.replace('Options buildOptions() {','Options buildOptions() throws IOException {')
            s=s.replace('options.socketFactory = new SSLSocketFactory();',
                'try { options.socketFactory = totalcross.net.ssl.SSLContext.getDefault().getSocketFactory(); } catch (java.security.NoSuchAlgorithmException e) { throw new IOException(e); }')
        f.write_text(s)
    template=(root/'pom.xml').read_text().replace('ReleaseProbe',name)
    if any(e.text=='KnowCodeXML' for e in pom.findall('.//{*}artifactId')):
        template=template.replace('</dependencies>','''<dependency>
      <groupId>com.totalcross.knowcode</groupId>
      <artifactId>KnowCodeXML</artifactId>
      <version>1.14</version>
    </dependency></dependencies>''')
    if (src/'dht.py').is_file():
        shutil.copyfile(src/'dht.py',dest/'dht.py')
        template=template.replace('<platforms>','<externalResources><externalResource>dht.py</externalResource></externalResources><platforms>')
    (dest/'pom.xml').write_text(template)
def check(dest):
    base=dest/'target/install'
    for system,mask in [('ios','*.ipa'),('android','*.apk'),('android','*.aab')]:
        p,=(base/system).glob(mask)
        with zipfile.ZipFile(p) as z:
            if not z.namelist() or z.testzip():raise ValueError(mask)
    for system in ['linux','linux_arm','linux_arm64','macos','win32']:
        folder=base/system
        vm={'win32':'tcvm.dll','macos':'libtcvm.dylib'}.get(system,'libtcvm.so')
        if not (folder/vm).stat().st_size:raise ValueError(vm)
        if not any(f.stat().st_size and f.with_suffix('.tcz').is_file() for f in folder.iterdir()
                   if f.is_file() and f.suffix==('.exe' if system=='win32' else '')):raise ValueError(system)
def run():
    failures=[]
    with tempfile.TemporaryDirectory() as tmp:
        for repo,sha in revisions.items():
            checkout=Path(tmp)/repo
            env=os.environ.copy()
            env.pop('TOTALCROSS_ACTIVATION_KEY',None)
            subprocess.run(['git','clone','-q','--no-checkout',f'https://github.com/TotalCross/{repo}.git',checkout],env=env,check=True)
            subprocess.run(['git','-C',checkout,'checkout','-q','--detach',sha],env=env,check=True)
            for pom in sorted(checkout.glob('*/pom.xml' if repo=='embedded-samples' else 'pom.xml')):
                if repo=='embedded-samples' and not re.search(r'totalcross-sdk</artifactId>\s*<version>7\.',pom.read_text()):continue
                n=pom.parent.name
                dest=Path(tmp)/'consumer'/n
                print('::group::'+n,flush=True)
                try:
                    prepare(pom.parent,dest)
                    subprocess.run(['mvn','-B','-ntp','-s',str(root/'central.xml'),'-gs',str(root/'central.xml'),
                      '-Dmaven.repo.local='+os.environ['RUNNER_TEMP']+'/m2-probe','package'],cwd=dest,check=True,timeout=300)
                    check(dest)
                    print('VERIFIED',n,flush=True)
                except Exception as e:
                    failures.append(n)
                    print('INCOMPLETE',n,str(e),flush=True)
                finally:print('::endgroup::',flush=True)
    if failures:raise SystemExit('Failed samples: '+', '.join(failures))
if __name__=='__main__':run()
