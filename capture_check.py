"""Developer-only packaged smoke check; writes a bounded report, never browser secrets."""
import hashlib,json,os,sys,threading,traceback
from pathlib import Path
import requests
from live_capture import capture_video
from core import media_headers

def main():
    root=Path(os.environ.get('DOUYIN_CAPTURE_CHECK_DIR',str(Path.cwd()/'capture-check')));root.mkdir(parents=True,exist_ok=True)
    try:
        m=capture_video('7698574941641280811',root/'浏览器',[],threading.Event(),lambda p:None,timeout=60,headless=True)
        assert m['source']=='浏览器实时捕获'
        v=m['variants'][0];s=requests.Session();s.trust_env=False;h=media_headers(v,v['urls'][0]);h['Range']='bytes=0-65535'
        with s.get(v['urls'][0],headers=h,timeout=(10,15)) as r:
            r.raise_for_status();assert r.status_code==206 and len(r.content)==65536
        report={'packaged':bool(getattr(sys,'frozen',False)),'id':m['id'],'source':m['source'],'variants':len(m['variants']),'range_probe_bytes':65536,'ok':True}
        (root/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8');return 0
    except Exception:
        (root/'error.txt').write_text(traceback.format_exc(),encoding='utf8');return 1
