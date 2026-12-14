"""Verify the three shared fixtures using KiCad 10 with standard libraries installed.

Runs ERC, DRC and schematic parity on temporary copies so the CAD files stay unchanged.
"""
from pathlib import Path
import json
import os
import shutil
import subprocess
import tempfile

SOURCE = Path(__file__).resolve().parent
BOARDS = {'07':'lpad_150_50', '08':'osl_starjig', '09':'coil_jig'}

def main():
    env = dict(os.environ)
    with tempfile.TemporaryDirectory() as wd:
        root = Path(wd)
        defaults = Path('/usr/share/kicad')
        if (defaults/'template/fp-lib-table').exists() and (defaults/'template/sym-lib-table').exists():
            top = root/'profile/10.0'
            top.mkdir(parents=True)
            for table in ['fp-lib-table','sym-lib-table']:
                shutil.copy2(defaults/'template'/table,top)
            env['KICAD_CONFIG_HOME'] = str(top.parent)
            env['KICAD10_SYMBOL_DIR'] = str(defaults/'symbols')
            env['KICAD10_FOOTPRINT_DIR'] = str(defaults/'footprints')
        shutil.copytree(SOURCE, root/'copy',ignore=shutil.ignore_patterns('.work','__pycache__'))
        for ref, name in BOARDS.items():
            board = root/'copy'/name/name
            for stage,kind in [('erc','sch'),('drc','pcb')]:
                report = root/(name+'_'+stage+'.json')
                cmd = ['kicad-cli',kind,stage,'--format','json','--severity-all','-o',str(report)]
                if stage == 'drc':
                    cmd.extend(['--schematic-parity','--refill-zones','--all-track-errors'])
                cmd.append(str(board.with_suffix('.kicad_'+kind)))
                subprocess.run(cmd, env=env, check=True, stdout=subprocess.DEVNULL)
                result = json.loads(report.read_text(encoding='utf8'))
                issues = (sum([s['violations'] for s in result['sheets']],[]) if stage=='erc'
                          else result['violations']+result['unconnected_items']+result['schematic_parity'])
                print(ref, name, stage, len(issues))
                if issues:
                    raise ValueError(issues[:3])
if __name__=='__main__':
    main()
    import sys
    subprocess.run([sys.executable,str(SOURCE/'check_fixture.py')],check=True)
