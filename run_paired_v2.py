"""Run from the extracted automation folder with python3 run_paired_v2.py."""
import argparse, csv, re, shutil, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--trials', type=int, default=50, help='seeds per condition')
p.add_argument('--jobs', type=int, default=4)
args = p.parse_args()
if min(args.jobs, args.trials) < 1:
    p.error('Use positive trial and job counts')
root = Path.cwd()
arena = (root/'arena.argos').read_text()
main = (root/'main.bzz').read_text()
comm = (root/'dance_communication.bzz').read_text()
out = Path(tempfile.mkdtemp(prefix='paired_', dir=root))
print('Results in', out, flush=True)
conditions = {'control': set(), 'six_low': set(range(2,8))}
ids = set(range(20))

def sub(pattern, replacement, text):
    result, n = re.subn(pattern, lambda _: replacement, text, flags=re.M)
    if n != 1:
        raise ValueError('Expected one match in the supplied project for '+pattern)
    return result

# One argument requests a zero-mean Gaussian even on Buzz builds that
# accidentally read the first argument twice in the two-argument form.
comm = comm.replace('math.rng.gaussian(comm_noise_sd_rad, 0.0)',
                    'math.rng.gaussian(comm_noise_sd_rad)')
for name, bad in conditions.items():
    d = out/name
    d.mkdir()
    for f in root.glob('*.bzz'):
        shutil.copy2(f, d/f.name)
    # Replace only the fault selection in the working copy, including
    # any consecutive duplicate calls in the supplied controller.
    code = main
    for key, value in [('ENABLE_FAULTS',int(bool(bad))), ('FAULT_NOISE_RAD',0.15), ('FAULT_RED_GAIN',0.8)]:
        code = sub(r'^[ \t]*'+key+r'[ \t]*=[^\n]*',f'{key} = {value}',code)
    pattern = (r'^[ \t]*var\s+faulty\s*=\s*0\s*'
               r'if\s*\([^{}]*\)\s*\{\s*faulty\s*=\s*1\s*\}'
               r'(?:\s*comm_start\s*\([^()]*\))+')
    block = """    var faulty = 0
    if(ENABLE_FAULTS == 1 and id >= 2 and id <= 7) {
        faulty = 1
    }
    comm_start(faulty, FAULT_NOISE_RAD, FAULT_RED_GAIN)
    log("CONFIG,", id, ",", faulty, ",", comm_noise_sd_rad, ",", comm_weak_gain)"""
    code = sub(pattern,block,code)
    (d/'dance_communication.bzz').write_text(comm)
    (d/'main.bzz').write_text(code)
    subprocess.run(['bzzc','main.bzz'],cwd=d,check=True)

def run(name, seed):
    d = out/name
    xml = sub(r'random_seed="[0-9]+"',f'random_seed="{seed}"',arena)
    config = d/f'arena_{seed}.argos'
    config.write_text(xml)
    log = d/f'run_{seed}.log'
    with log.open('w') as f:
        proc = subprocess.run(['argos3','-n','-z','-c',config.name],cwd=d,stdout=f,stderr=subprocess.STDOUT)
    text = re.sub(r'\x1b\[[0-9;]*m','',log.read_text(errors='replace'))
    if proc.returncode or re.search(r'FATAL|terminated abnormally|not ready to execute',text):
        raise RuntimeError(log)
    settings = {}
    results = {}
    for line in text.splitlines():
        m = re.search(r'\b(CONFIG|FINAL),(.+)$',line)
        if not m:
            continue
        i,*values = m[2].split(',')
        i = int(i)
        if m[1]=='CONFIG':
            if i in settings:
                raise ValueError(log)
            settings[i] = tuple(map(float,values))
        else:
            if i in results or len(values)!=2 or any(int(k) not in (0,1,2) for k in values):
                raise ValueError(log)
            results[i] = tuple(map(int,values))
    expected = {i: ((1,.15,.8) if i in conditions[name] else (0,0,1)) for i in ids}
    if settings != expected or set(results)!=ids:
        raise ValueError('Wrong robot settings or incomplete results in '+str(log))
    return results

# Validate the first pair before scheduling the rest of a large batch.
errors = []
with ThreadPoolExecutor(args.jobs) as pool:
    jobs = {pool.submit(run,n,1):(n,1) for n in conditions}
    for job in jobs:
        job.result()
    jobs.update({pool.submit(run,n,s):(n,s) for s in range(2,args.trials+1) for n in conditions})
    for k,f in enumerate(as_completed(jobs),1):
        n,s = jobs[f]
        try:
            rows = f.result()
        except Exception as exc:
            errors.append((n,s,str(exc)))
            print('FAILED',n,s,exc,flush=True)
            continue
        d = out/n
        for file,header,data in [
            ('final.csv',['seed','id','choice','location'],[[s,i,*rows[i]] for i in sorted(rows)]),
            ('summary.csv',['seed','lost','green','red','loc_0','loc_1','loc_2'],
             [[s]+[sum(v[j]==label for v in rows.values()) for j in (0,1) for label in range(3)]])]:
            with (d/file).open('a',newline='') as handle:
                writer = csv.writer(handle)
                if handle.tell()==0:
                    writer.writerow(header)
                writer.writerows(data)
        print(f'{k}/{len(jobs)} validated {n} seed {s}',flush=True)
if errors:
    raise SystemExit(f'Incomplete batch. Failed runs: {errors}')
print(f'Complete. {args.trials} validated trials per group. Match rows by seed.')
