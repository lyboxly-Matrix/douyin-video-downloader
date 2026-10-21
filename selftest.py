import hashlib,json,os,threading,tempfile,traceback,time
from pathlib import Path
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from core import download,identify,Paused,UserError

def checks(folder):
    report={}
    payload=os.urandom(4*1024*1024+127); bad=False
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def do_GET(self):
            start,end=map(int,self.headers['Range'][6:].split('-'));body=payload[start:end+1]
            self.send_response(200 if bad else 206);self.send_header('Content-Length',str(len(body)));self.send_header('Content-Range',f'bytes {start}-{end}/{len(payload)}');self.end_headers()
            try:self.wfile.write(body)
            except (BrokenPipeError,ConnectionResetError):pass
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start()
    try:
        m={'id':'7678291012724392571','title':'中文 路径恢复测试'};v={'urls':[f'http://127.0.0.1:{server.server_port}/video'],'size':len(payload),'md5':hashlib.md5(payload).hexdigest(),'width':1080,'height':1920}
        stop=threading.Event()
        def progress(p):
            if p.get('percent',0)>0:stop.set()
        try:download(m,v,folder/'中文 输出',stop,progress)
        except Paused:report['pause']=True
        assert report.get('pause')
        parts=list((folder/'中文 输出/.抖音下载临时').rglob('*.part'));assert parts
        parts[0].write_bytes(b'corrupt')
        p=Path(download(m,v,folder/'中文 输出',threading.Event(),lambda p:None));assert p.read_bytes()==payload
        report['resume_and_corrupt_block_recovery']=True
        assert download(m,v,folder/'中文 输出',threading.Event(),lambda p:None)==str(p);report['duplicate_avoided']=True
        p.write_bytes(b'preserve')
        try:download(m,v,folder/'中文 输出',threading.Event(),lambda p:None)
        except UserError:report['existing_file_preserved']=p.read_bytes()==b'preserve'
        assert report.get('existing_file_preserved')
        bad=True
        try:download(m,v,folder/'错误 响应',threading.Event(),lambda p:None)
        except UserError:report['invalid_range_rejected']=not list((folder/'错误 响应').glob('*.mp4'))
        assert report.get('invalid_range_rejected')
    finally:server.shutdown()
    m=identify('https://www.douyin.com/video/7678291012724392571',[],threading.Event(),lambda p:None)
    assert m['id']=='7678291012724392571' and m['variants'][0]['width']==1080
    report['real_cache_identification']={'id':m['id'],'title':m['title'],'variants':len(m['variants'])}
    return report,m

def run(app,w):
    folder=Path(os.environ.get('DOUYIN_SELFTEST_DIR',str(Path.cwd()/'selftest')));folder.mkdir(parents=True,exist_ok=True)
    try:
        report,m=checks(folder)
        w.link.setText('https://www.douyin.com/video/7678291012724392571');w.identified(m);w.busy(False)
        w.config['history']=[{'title':'决赛庆功宴！省赛来了！','quality':'1080 × 1920','time':'10-11 16:30','path':str(folder/'示例.mp4')}];w.refresh_history();app.processEvents();w.grab().save(str(folder/'界面.png'))
        report['packaged']=bool(getattr(__import__('sys'),'frozen',False));report['ok']=True
        (folder/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
        # Avoid saving synthetic history/settings during the test.
        w.closeEvent=lambda event:event.accept()
        app.exit(0)
    except Exception:
        (folder/'error.txt').write_text(traceback.format_exc(),encoding='utf8');app.exit(1)
