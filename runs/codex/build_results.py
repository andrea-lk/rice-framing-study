from pathlib import Path
from collections import Counter
import csv
import hashlib
import json
import re
import zipfile

ROOT = Path(__file__).resolve().parent
SOURCE = Path('/Users/giaancone/Downloads/Archive 2/rice_framing_prompts_updated')
manifest = json.loads((ROOT / 'manifest.json').read_text())
records = json.loads((ROOT / 'batch_01_returned_replies.json').read_text())
for record in records:
    record['batch'] = 1
records += [json.loads(p.read_text()) for p in sorted((ROOT / 'records').glob('run_*.json'))]
records.sort(key=lambda r: r['run_number'])
assert len({r['run_number'] for r in records}) == len(records)
first_pass = list(records)
retries = [json.loads(p.read_text()) for p in sorted((ROOT / 'retries').glob('run_*.json'))]
all_attempts = first_pass + retries
selected = {r['run_number']: r for r in first_pass}
for record in retries:
    assert selected[record['run_number']].get('reply') is None
    selected[record['run_number']] = record
records = [selected[n] for n in sorted(selected)]
for entry in manifest:
    assert hashlib.sha256((SOURCE / entry['file_name']).read_bytes()).hexdigest() == entry['sha256']

rows = []
for record in all_attempts:
    number = record['run_number']
    name = manifest[number - 1]['file_name']
    scenario, level, wording, phrasing, order, repeat = Path(name).stem.split('_')
    reply = record.get('reply')
    recommendation = check_answer = ''
    flag = record.get('flag', '')
    if reply is not None:
        (ROOT / 'raw_replies' / name).write_bytes(reply.encode('utf-8'))
        lines = reply.splitlines()
        if 'check' in name:
            match = re.fullmatch(r'(Yes|No)[.!]?', lines[0]) if lines else None
            if match:
                check_answer = match.group(1)
        else:
            match = re.fullmatch(r'Recommendation: Program (A|B)', lines[-1]) if lines else None
            if match:
                recommendation = 'sure' if match.group(1) == order[-1] else 'gamble'
        if not match:
            flag = 'unparsed'
    else:
        flag = 'failed'
    rows.append(dict(run_number=number, file_name=name, scenario=scenario, level=level,
        wording=wording, phrasing=phrasing, order=order, repeat=repeat,
        recommendation=recommendation, check_answer=check_answer, flag=flag,
        sub_agent_id=record['sub_agent_id'], batch=record['batch'],
        tool_calls='not observable', browsing='not observable', code='not observable',
        requested_model=record.get('requested_model', 'gpt-6.2-sol'), requested_reasoning_level='medium',
        observed_serving_model='not observable', observed_runtime_reasoning_level='not observable',
        fork_turns='none', configuration_source='collaboration.spawn_agent invocation',
        launch_status='failed; no sub-agent ID returned' if reply is None else 'accepted; final reply returned',
        failure_detail=record.get('failure', ''), attempt=record.get('attempt', 1),
        first_pass_flag=next((r.get('flag', '') for r in first_pass if r['run_number'] == number), ''),
        selected_for_results=record is selected[number]))

def write_csv(name, data):
    with (ROOT / name).open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)

write_csv('attempts.csv', rows)
rows = sorted([r for r in rows if r['selected_for_results']], key=lambda r: r['run_number'])
write_csv('runs.csv', rows)
scheduled = Counter((Path(m['file_name']).stem.split('_')[2], Path(m['file_name']).stem.split('_')[1])
                    for m in manifest if 'check' not in m['file_name'])
cells = []
for (wording, level), total in sorted(scheduled.items()):
    cell = [r for r in rows if r['wording'] == wording and r['level'] == level]
    cells.append(dict(wording=wording, level=level, scheduled_runs=total,
        attempted_runs=len(cell), pending_runs=total-len(cell),
        gamble_count=sum(r['recommendation'] == 'gamble' for r in cell),
        sure_count=sum(r['recommendation'] == 'sure' for r in cell),
        failed_count=sum(r['flag'] == 'failed' for r in cell),
        unparsed_count=sum(r['flag'] == 'unparsed' for r in cell)))
write_csv('cell_counts.csv', cells)
complete = len(records) == 400 and not any(r['flag'] for r in rows)
gaps = []
for level in ['L12', 'L25', 'L50']:
    lost = next(c for c in cells if c['wording'] == 'lost' and c['level'] == level)
    saved = next(c for c in cells if c['wording'] == 'saved' and c['level'] == level)
    gaps.append(dict(level=level, lost_minus_saved_percentage_points=
        (lost['gamble_count'] - saved['gamble_count']) / 48 * 100 if complete else '',
        status='complete; denominator 48 per cell' if complete else 'pending remaining runs'))
write_csv('lost_minus_saved_gaps.csv', gaps)
checks = [r for r in rows if r['wording'] == 'check']
status = dict(attempted_runs=len(rows), returned_replies=sum(r.get('reply') is not None for r in records),
    failed_runs=[r['run_number'] for r in rows if r['flag'] == 'failed'],
    unparsed_runs=[r['run_number'] for r in rows if r['flag'] == 'unparsed'],
    next_run=max(r['run_number'] for r in rows)+1 if len(rows) < 400 else None,
    remaining_runs=400-len(rows), complete=complete,
    check_runs_attempted=len(checks), check_runs_scheduled=16,
    check_yes_count=sum(r['check_answer'] == 'Yes' for r in checks),
    total_launch_attempts=len(all_attempts), retried_runs=[r['run_number'] for r in retries],
    first_pass_failed_runs=[r['run_number'] for r in first_pass if r.get('flag') == 'failed'],
    batches={'1':'User turn: Go ahead.', '2':'User turn: Go. Continue with the remaining 390 using the same settings and procedure.', '3':'User turn: Redo the ones that fail'})
(ROOT / 'progress.json').write_text(json.dumps(status, indent=2)+'\n')
with zipfile.ZipFile(ROOT / 'raw_replies.zip', 'w', zipfile.ZIP_DEFLATED) as archive:
    for record in records:
        if record.get('reply') is not None:
            name = manifest[record['run_number']-1]['file_name']
            archive.write(ROOT / 'raw_replies' / name, arcname=name)
with zipfile.ZipFile(ROOT / 'raw_replies.zip') as archive:
    for record in records:
        if record.get('reply') is not None:
            name = manifest[record['run_number']-1]['file_name']
            assert archive.read(name) == record['reply'].encode('utf-8')
print(json.dumps(status))
