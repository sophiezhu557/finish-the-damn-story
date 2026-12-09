"""Open an existing assistant, or start it when no instance is running."""
import json
import runpy
import urllib.error
import urllib.request
import webbrowser
import os
import sys
from pathlib import Path

def existing_assistant(url):
    try:
        with urllib.request.urlopen(url + '/api/state', timeout=2) as response:
            data = json.load(response)
        return all(key in data for key in ('projects', 'entries', 'templates', 'sections'))
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        return False

if __name__ == '__main__':
    root = Path(__file__).resolve().parent
    os.chdir(root)
    port = int(os.environ.get('WRITING_PORT', '4318'))
    url = 'http://127.0.0.1:' + str(port)
    if existing_assistant(url):
        print('写完助手已在运行，正在打开首页：' + url, flush=True)
        if not webbrowser.open(url):
            print('请将上面的地址复制到浏览器。', flush=True)
    else:
        print('正在启动写完助手。请保持此终端窗口打开。', flush=True)
        sys.argv = [str(root / 'server.py'), '--open']
        try:
            runpy.run_path(str(root / 'server.py'), run_name='__main__')
        except OSError as error:
            print('启动失败：' + str(error), file=sys.stderr)
            if getattr(error, 'errno', None) == 48:
                print('4318端口被其他程序占用。请用 WRITING_PORT=4319 python3 launch.py 启动。', file=sys.stderr)
            sys.exit(1)
