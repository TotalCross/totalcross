# Copyright (C) 2026 Amalgam Solucoes em TI Ltda
#
# SPDX-License-Identifier: LGPL-2.1-only

"""Verify mobile packages locally. Physical sessions belong to the performance lab."""
from pathlib import Path
import hashlib
import zipfile

def inspect_mobile(base):
    for platform,extension,member in [('ios','ipa','Info.plist'),('android','apk','AndroidManifest.xml')]:
        app,=(Path(base)/platform).glob('*.'+extension)
        with zipfile.ZipFile(app) as z:
            if z.testzip() or not any(n.endswith(member) for n in z.namelist()):
                raise ValueError(app.name)
        print(app.name,hashlib.sha256(app.read_bytes()).hexdigest())

if __name__=='__main__':
    inspect_mobile('target/install')
