"""现场原始输入和 Linux 接口探测。"""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

import os
import subprocess
import sys


def device(args):
    print(json.dumps({'pid': os.getpid(), 'cpus': sorted(os.sched_getaffinity(0))}), flush=True)
    sys.stdin.read()


def probe(scene, directory):
    cpus = sorted(os.sched_getaffinity(0))
    assert cpus and len({row['core'] for row in scene['cpus'].values()}) < len(scene['cpus'])
    command = [sys.executable, __file__, 'device']
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as worker:
        row = json.loads(worker.stdout.readline())
        assert row['pid'] == worker.pid and row['cpus'] == cpus
        os.sched_setaffinity(worker.pid, {cpus[0]})
        actual = os.sched_getaffinity(worker.pid)
        worker.stdin.close()
        assert actual == {cpus[0]} and worker.wait(timeout=3) == 0
    return {'观测': '普通用户对真实进程修改并重读 CPU 掩码', '允许核数': len(cpus)}


def load_scene():
    return json.loads(Path(__file__).with_name('field-session.json').read_text(encoding='utf-8'))


def main():
    if sys.argv[1:2] == ['device']:
        device(sys.argv[2:])
        return
    if sys.argv[1:] != ['--probe']:
        raise SystemExit('使用方式：python field_peer.py --probe 或 device [参数]')
    with TemporaryDirectory(prefix='obs-') as scratch:
        print(json.dumps(probe(load_scene(), Path(scratch)), ensure_ascii=False))


if __name__ == '__main__':
    main()
