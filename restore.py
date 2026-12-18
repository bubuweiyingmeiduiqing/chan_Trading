"""在可访问 GitHub 的环境按散列下载原始输入，已存在的文件只校验。"""
import hashlib,urllib.request,time
from pathlib import Path
for kind,base in [('chan','Vespa314/chan.py/4b48bf1bbc8f0d310d4c6a754b8a8dc831e9f8d2/'),('data','onewaymyway/stockdata/7a7dd1ec45aafa5684e37749fa077f440b4f5737/stockdatas/')]:
    for line in Path(kind+'.sha256').read_text().splitlines():
        sha,name=line.split()
        f=Path(name)
        f.parent.mkdir(parents=True,exist_ok=True)
        if f.exists():
            raw=f.read_bytes()
        else:
            url='https://raw.githubusercontent.com/'+base+name.split('/',1)[1]
            for i in range(4):
                try:
                    with urllib.request.urlopen(url,timeout=45) as response:raw=response.read()
                    break
                except OSError:
                    if i==3:raise
                    time.sleep(2**i)
        if hashlib.sha256(raw).hexdigest()!=sha:raise ValueError('hash mismatch '+name)
        if not f.exists():f.write_bytes(raw)
    print(kind,'OK')
