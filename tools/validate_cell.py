"""Regenerate source-matched routes only after dense geometric preflight succeeds."""
import hashlib
import json
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from robotics.core.model import RobotModel
from robotics.cell.station import SwapStation
from robotics.cell.cell_plan import build,signature


def main():
    entries={}
    for count in (4,6,8):
        s=SwapStation(RobotModel())
        s.settings['bolt_count']=count;s.bolts=s.make_bolts()
        started=time.monotonic()
        plan=build(s,validate=True,force=True)
        # JSON object keys are strings; hash the exact representation stored on disk.
        plan=json.loads(json.dumps(plan))
        raw=json.dumps(plan,sort_keys=True,separators=(',',':'))
        entries[signature(s.model,count)]={'plan':plan,'sha256':hashlib.sha256(raw.encode()).hexdigest(),
                                         'bolt_count':count,'dense_preflight':True}
        print(f'{count} bolts: dense preflight passed ({time.monotonic()-started:.1f}s)',flush=True)
    destination=ROOT/'config'/'cell_routes.json'
    temporary=destination.with_suffix('.tmp')
    temporary.write_text(json.dumps(entries,separators=(',',':')),encoding='utf-8')
    temporary.replace(destination)
    print('Saved config/cell_routes.json; live swept collision checks remain enabled.',flush=True)


if __name__=='__main__':main()
