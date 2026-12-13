# Copyright (C) 2026 Amalgam Solucoes em TI Ltda
#
# SPDX-License-Identifier: LGPL-2.1-only

"""Use AWS CLI credentials and existing AWS Device Farm pools. Runs incur Device Farm usage."""
import json,os,subprocess,time,sys
from pathlib import Path
def aws(*args):
    return json.loads(subprocess.check_output(['aws','devicefarm',*args,'--region','us-west-2','--output','json','--no-cli-pager']))
def wait(kind,arn,limit):
    end=time.monotonic()+limit
    while time.monotonic()<end:
        r=aws('get-'+kind,'--arn',arn)[kind]
        if r['status'] in ['FAILED','ERRORED','STOPPED']:raise RuntimeError(kind+' failed')
        if r['status'] in ['SUCCEEDED','COMPLETED']:return r
        time.sleep(15)
    raise TimeoutError(arn)
def main():
    project=os.environ['DEVICE_FARM_PROJECT_ARN']
    pools={p:os.environ['DEVICE_FARM_'+p+'_POOL_ARN'] for p in ['ANDROID','IOS']}
    if not project or not all(pools.values()):raise ValueError('Missing Device Farm configuration')
    apps={}
    for system,ext in [('ANDROID','apk'),('IOS','ipa')]:
        app,=[p for p in Path('.').rglob('*.'+ext) if p.parent.name==system.lower()]
        u=aws('create-upload','--project-arn',project,'--name',app.name,'--type',system+'_APP')['upload']
        # Avoid writing the pre-signed URL to logs or subprocess error messages.
        import urllib.request
        try:
            with urllib.request.urlopen(urllib.request.Request(u['url'],data=app.read_bytes(),method='PUT'),timeout=180):pass
        except Exception:raise RuntimeError('Upload failed: '+system) from None
        wait('upload',u['arn'],600)
        apps[system]=u['arn']
    runs={}
    for system,arn in apps.items():
        test={'type':'BUILTIN_FUZZ'}
        if system=='ANDROID':test['parameters']={'event_count':'15','throttle':'1000','seed':'73'}
        run=aws('schedule-run','--project-arn',project,'--device-pool-arn',pools[system],
          '--app-arn',arn,'--name','ReleaseProbe 7.3.0 '+system,'--test',json.dumps(test),
          '--execution-configuration',json.dumps({'jobTimeoutMinutes':10,'videoCapture':True}))['run']
        runs[system]=run['arn']
        print(system,run['arn'],flush=True)
    failures=[]
    for system,arn in runs.items():
        r=wait('run',arn,2400)
        jobs=aws('list-jobs','--arn',arn)['jobs']
        print(system,r['result'],[(j.get('device',{}).get('name'),j['result']) for j in jobs])
        videos=[v for v in aws('list-artifacts','--arn',arn,'--type','FILE')['artifacts'] if v['type']=='VIDEO']
        print(system,len(videos),'videos. Check the foreground app for 10 seconds in Device Farm.')
        if not jobs or r['result']!='PASSED' or any(j['result']!='PASSED' for j in jobs):failures.append(system)
    if failures:sys.exit('Failed: '+','.join(failures))
if __name__=='__main__':main()
