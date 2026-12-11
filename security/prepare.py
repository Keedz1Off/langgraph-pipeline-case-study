"""Prepare fresh complete target checkouts and explicit reviewed case patches."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from run import ROOT, base_config, load


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--variant')
    parser.add_argument('--review-base')
    parser.add_argument('--output',type=Path,default=ROOT/'targets')
    args=parser.parse_args()
    config=load(ROOT/'security/live.json')
    variant=args.variant or config.get('default_variant','current')
    if variant not in config.get('variants',['current']):
        raise SystemExit('Unknown variant')
    old,_,_=base_config(args.review_base,config)
    old_subjects={s['id']:s for s in old['subjects']}
    for subject in config['subjects']:
        key=subject['id']
        if key=='case':continue
        target=args.output.resolve()/key
        if target.exists():
            raise SystemExit(f'Existing target is preserved: {target}; run with it or choose a fresh --output directory')
        target.mkdir(parents=True)
        commands=[['init','-q',str(target)],['-C',str(target),'remote','add','origin',subject['repository']],
                  ['-C',str(target),'fetch','--depth=1','origin',subject['commit']],
                  ['-C',str(target),'checkout','--detach','FETCH_HEAD']]
        for command in commands:
            subprocess.run(['git',*command],check=True)
        previous=old_subjects[key]['commit']
        if previous!=subject['commit']:
            subprocess.run(['git','-C',str(target),'fetch','--depth=1',subject['repository'],previous],check=True)
        for name in config.get('patches',{}).get(variant,[]):
            patch=(ROOT/name).resolve()
            if not patch.is_relative_to(ROOT):
                raise SystemExit('Patch path escapes the case repository')
            expected=config['patch_sha256'][name]
            if hashlib.sha256(patch.read_bytes()).hexdigest()!=expected:
                raise SystemExit('Case patch hash mismatch: '+name)
            subprocess.run(['git','-C',str(target),'apply','--check',str(patch)],check=True)
            subprocess.run(['git','-C',str(target),'apply',str(patch)],check=True)
    print('Complete pinned sources ready; execute the real scenarios with security/run.py')


if __name__=='__main__':
    main()
