"""Copy the seventh pass's agent reports out of the session's workflow journals into
docs/pass7/, one file per agent, so that a later session can read them without this chat.

    ~/.local/share/crown-cad/bin/python -I hardware/cad/master/tools/pass7_reports.py

Re-run it whenever another agent has finished; it rewrites every file. What the pass is
and where it stopped is docs/pass7/README.md, written by hand.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'docs', 'pass7')
RUNS = os.path.expanduser('~/.claude/projects/-Users-kai-Documents-SideProjects-Gizmo/'
                          '9842c973-2c59-4a93-b236-625e6d32a514/subagents/workflows')
WORKFLOWS = (('wf_9a92e7d9-c67', 'studies'), ('wf_6860b61f-8ef', 'dictated-list'), ('wf_8761bab1-bfc', 'engravings'))


def render(label, wf, res):
    out = ['# %s' % label, '', 'Agent report, copied as it was returned (%s). Not edited.' % wf, '']
    if not isinstance(res, dict):
        return '\n'.join(out + [str(res), ''])
    if 'defects' in res:
        out += ['**Verdict: %s**' % ('holds' if res.get('ok') else 'defects found'), '']
        out += ['## Defects', '']
        for d in res.get('defects', []):
            out += ['### %s: %s' % (d.get('severity', '?'), d.get('claim', '')), '',
                    '- **Evidence:** %s' % d.get('evidence', ''), '- **Fix:** %s' % d.get('fix', ''), '']
        out += ['## What was checked', ''] + ['- %s' % c for c in res.get('checked', [])] + ['']
        return '\n'.join(out)
    out += ['## Summary', '', res.get('summary', ''), '']
    if res.get('numbers'):
        out += ['## Numbers', '', '| what | value |', '|---|---|']
        out += ['| %s | %s |' % (str(n.get('what', '')).replace('|', '/'), str(n.get('value', '')).replace('|', '/'))
                for n in res['numbers']] + ['']
    out += ['## For the main session', '', res.get('for_main', ''), '']
    out += ['## Open', ''] + ['- %s' % o for o in res.get('open', [])] + ['']
    out += ['## Files', ''] + ['- `%s`' % f for f in res.get('files', [])] + ['']
    return '\n'.join(out)


def main():
    os.makedirs(OUT, exist_ok=True)
    rows = []
    for wf, short in WORKFLOWS:
        path = os.path.join(RUNS, wf, 'journal.jsonl')
        if not os.path.exists(path):
            continue
        entries = [json.loads(line) for line in open(path) if line.strip()]
        label = {e['agentId']: e['label'] for e in entries if e.get('type') == 'started'}
        done = {}
        for e in entries:
            if e.get('type') != 'result':
                continue
            res = e.get('result')
            if isinstance(res, str):
                try:
                    res = json.loads(res)
                except ValueError:
                    import ast
                    try:
                        res = ast.literal_eval(res)
                    except (ValueError, SyntaxError):
                        pass
            done[e['agentId']] = res
        for aid, lab in label.items():
            name = '%s--%s.md' % (short, lab.replace(':', '-'))
            if aid in done:
                with open(os.path.join(OUT, name), 'w') as fh:
                    fh.write(render(lab, short, done[aid]))
                res = done[aid]
                state = 'reported'
                if isinstance(res, dict) and 'defects' in res:
                    sev = [d.get('severity') for d in res['defects']]
                    state = 'holds' if res.get('ok') else 'defects: ' + ', '.join(sev)
                    if res.get('ok') and sev:
                        state += ' (%d minor)' % len(sev)
            else:
                state = 'STILL RUNNING or stopped: no report'
                name = ''
            rows.append((short, lab, state, name))
    for short, lab, state, name in rows:
        print('%-14s %-28s %-40s %s' % (short, lab, state, name))


if __name__ == '__main__':
    main()
