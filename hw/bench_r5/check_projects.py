"""Run KiCad 10 ERC, DRC, schematic parity and zone refill against copies, never the design files."""
import os,sys,hashlib,shutil,json,csv,tempfile,subprocess,concurrent.futures
from pathlib import Path
root=Path(__file__).resolve().parent
ids={'lisn_main':'01','ISN_2P':'02-2P','ISN_4P':'02-4P','RX_M4':'05A+05B','lpad_150_50':'07','osl_starjig':'08','coil_jig':'09','H20-1':'12','H10-1':'13','H05-1':'14','E-1':'15','Preamp_GALI74':'16'}
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check(board0):
    rel=board0.relative_to(root)
    label=ids[rel.stem]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        shutil.copytree(root/rel.parts[0],d/rel.parts[0],ignore=shutil.ignore_patterns('*.kicad_prl','*.lck','__pycache__'))
        fp=d/rel
        assert fp.with_suffix('.kicad_pro').is_file()
        env=os.environ.copy()
        # Parallel KiCad invocations must not share the process lock directory.
        env.update(TMPDIR=str(d), TEMP=str(d), TMP=str(d), XDG_RUNTIME_DIR=str(d))
        base=Path('/usr/share/kicad')
        if all((base/'template'/x).exists()for x in ('sym-lib-table','fp-lib-table')):
            cfg=d/'config'/'10.0';cfg.mkdir(parents=True)
            env.update(KICAD_CONFIG_HOME=str(cfg.parent),KICAD10_SYMBOL_DIR=str(base/'symbols'),KICAD10_FOOTPRINT_DIR=str(base/'footprints'))
            for x in ('sym-lib-table','fp-lib-table'):shutil.copy2(base/'template'/x,cfg)
        def execute(kind):
            sch=kind=='sch';file=fp.with_suffix('.kicad_'+kind);r=d/(kind+'.json')
            a=['kicad-cli',kind,'erc'if sch else'drc','--format','json','--severity-all','-o',str(r)]
            if not sch:a+=['--schematic-parity','--refill-zones','--all-track-errors']
            subprocess.run(a+[str(file)],env=env,cwd=fp.parent,check=True,stdout=subprocess.DEVNULL)
            return json.loads(r.read_text(encoding='utf8'))
        ec=execute('sch');dc=execute('pcb')
        violations=[a for sheet in ec['sheets']for a in sheet['violations']]
        stats=[len(violations)]+[len(dc[key])for key in ['violations','unconnected_items','schematic_parity']]
        if any(stats):
            for err in (violations+dc['violations']+dc['unconnected_items']+dc['schematic_parity'])[:3]:print(label,err['type'],err['description'])
        row=[label,2 if rel.stem=='RX_M4'else 1,rel.as_posix(),dc['kicad_version'],*stats,digest(board0),digest(board0.with_suffix('.kicad_sch'))]
        print(label,stats,flush=True)
        return row
def quote_boards():
    history = {'lisn/M23', 'lisn/LISN_M22a', 'limiter/RX_M4'}
    pcbs = [p for p in root.rglob('*.kicad_pcb') if p.parent.relative_to(root).as_posix() not in history]
    if (root / 'lisn/M24/lisn_main.kicad_pcb' not in pcbs or
            root / 'limiter/RX_M42/RX_M4.kicad_pcb' not in pcbs or
            len(pcbs) != len(ids) or {p.stem for p in pcbs} != set(ids)):
        raise ValueError('Unexpected R5 quote board list. Check project paths before updating CAD_checks.csv.')
    return pcbs


if __name__=='__main__':
    pcbs=quote_boards()
    with concurrent.futures.ThreadPoolExecutor(3) as pool:rows=sorted(pool.map(check,pcbs))
    assert sum(row[1]for row in rows)==13
    with (root/'CAD_checks.csv').open('w',encoding='utf-8-sig',newline='')as f:
        w=csv.writer(f);w.writerow('ID Qty PCB KiCad ERC DRC Unconnected Schematic_parity PCB_SHA256 Schematic_SHA256'.split());w.writerows(rows)
    if any(any(row[4:8]) for row in rows):sys.exit('One or more reports need review.')
