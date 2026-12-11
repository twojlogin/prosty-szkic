#!/usr/bin/env python3
import os, tempfile, importlib, sys

_tmp = tempfile.NamedTemporaryFile(delete=False)
_tmp.close()
os.environ["DATA_FILE"] = _tmp.name

import config, storage, commands
importlib.reload(config); importlib.reload(storage); importlib.reload(commands)
from commands import handle_message

P='!'

def ok(name, cond):
    print(('OK  ' if cond else 'BAD ') + name)
    return bool(cond)

res=[]
res.append(ok('ping-like removed => no pong command', handle_message(P,'!ping','a','#t')['replies']==[]))
res.append(ok('about returns text', 'prosty-szkic' in (handle_message(P,'!about','a','#t')['replies'] or [''])[0]))
res.append(ok('help lists commands', '!about' in (handle_message(P,'!help','a','#t')['replies'] or [''])[0]))
res.append(ok('unknown command silent', handle_message(P,'!nosuch','a','#t')['replies']==[]))
res.append(ok('no prefix ignored', handle_message(P,'hello','a','#t')['replies']==[]))
res.append(ok('seen usage', 'Użycie' in (handle_message(P,'!seen','a','#t')['replies'][0])))
res.append(ok('tell usage', 'Użycie' in (handle_message(P,'!tell','a','#t')['replies'][0])))
handle_message(P,'!tell bob hi','arek','#t')
res.append(ok('tell delivered', any('hi' in r for r in handle_message(P,'hello','bob','#t')['replies'])))
res.append(ok('serwery returns list', 'Serwery' in (handle_message(P,'!serwery','a','#t')['replies'][0])))

print(f"{sum(res)}/{len(res)} PASS")
sys.exit(0 if all(res) else 1)
