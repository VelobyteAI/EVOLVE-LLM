import json, subprocess, sys, threading, time, urllib.request, urllib.error, pathlib, shutil, tempfile
image, config = sys.argv[1:]
work = pathlib.Path(tempfile.mkdtemp())
source = pathlib.Path('framework/menu/said.c').read_text()
source = source.replace('#include <stdio.h>', '#include <stdio.h>\n#include <unistd.h>').replace('    size_t at = 0;\n', '    size_t at = 0;\n    usleep(20000);\n')
source = source.replace('next[i] = 1000;', 'next[i] = 1000 + (batch_words * 7 + i * 13 + ++many * 31) % 500;').replace('static char menu', 'static uint32_t many;\nstatic char menu')
(work / 'said.c').write_text(source)
subprocess.run(['gcc', '-std=gnu11', '-D_DEFAULT_SOURCE', '-O2', '-I', 'framework/vendor', '-shared', '-fPIC', '-o', str(work / 'said.so'), str(work / 'said.c')], check=True)
shutil.copytree(image, work / 'image', ignore=shutil.ignore_patterns('engine'))
(work / 'image/offline.verdict').chmod(0o755)
(work / 'image/callable.conf').write_text(f'{work}/said.so\n\ntrusted\n')
c = json.load(open(config)); c['capacity'] = 2
json.dump(c, open(work / 'config.json', 'w'))
log = open(work / 'said', 'w')
server = subprocess.Popen(['./serve', str(work / 'image'), str(work / 'config.json')], stdout=open(work / 'ready', 'w'), stderr=log)
for _ in range(100):
    if 'ready' in (work / 'ready').read_text(): break
    time.sleep(.1)
def ask(path='/v1/chat/completions', most=40, **more):
    body = {'max_tokens': most, **({'prompt': 'Hi'} if path.endswith('/v1/completions') else {'messages': [{'role': 'user', 'content': 'Hi'}]}), **more}
    try:
        with urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{c["port"]}{path}', json.dumps(body).encode()), timeout=120) as r: return r.status, json.load(r)
    except urllib.error.HTTPError as e: return e.code, e.read().decode()[:200]
for tier in ('auto', 'default', 'flex', 'scale', 'priority', None, 7): print('service_tier', tier, ask(most=2, service_tier=tier)[0])
print('priority 5', *ask(most=2, priority=5))
print('a completion that asks for flex', ask('/v1/completions', most=2, service_tier='flex')[0])
def game(tier):
    order, threads = [], []
    def one(name, most, more):
        code, _ = ask(most=most, **more); order.append(name if code == 200 else f'{name}:{code}')
    def go(name, most, **more):
        t = threading.Thread(target=one, args=(name, most, more)); t.start(); threads.append(t); time.sleep(.02)
    go('A', 60); go('B', 80)
    for i in range(6): go(f'flex{i}', 40, **({'service_tier': 'flex'} if tier else {}))
    for i in range(4): go(f'chat{i}', 20)
    for t in threads: t.join()
    print('flex asked for:' if tier else 'nothing asked for:', *order)
game(False); game(True); game(True)
server.send_signal(2); print('server ended with', server.wait(20))
