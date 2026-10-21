import asyncio,hashlib,json,os,sys,threading,time,tempfile
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import core,live_capture,common
from PySide6.QtWidgets import QApplication
from app import UiManager
VID='7698574941641280811'
def item(vid):return {'aweme_id':vid,'desc':'实时捕获测试','author':{'nickname':'测试'},'video':{'duration':3000,'bit_rate':[{'format':'mp4','bit_rate':1000,'play_addr':{'url_list':['https://cdn.example/media.mp4'],'width':1080,'height':1920,'data_size':123,'file_hash':''}},{'format':'dash','play_addr':{'url_list':['https://cdn.example/dash'],'data_size':456}}]}}
def pump(app,condition,timeout=4):
    until=time.monotonic()+timeout
    while not condition():
        app.processEvents();time.sleep(.01)
        if time.monotonic()>until:raise AssertionError('GUI timeout')
def main():
    root=Path(__file__).parent/'live-capture-check';root.mkdir(exist_ok=True)
    assert core.media_from_response({'aweme_detail':item('9999999999999999999')},VID) is None
    assert core.media_from_response({'aweme_list':None},VID) is None
    m=core.media_from_response({'aweme_detail':item(VID)},VID);assert len(m['variants'])==1
    v=m['variants'][0];url=v['urls'][0];v['request_headers']={url:{'Cookie':'secret','Authorization':'Bearer test','Range':'bad','User-Agent':'capture-UA'}}
    assert core.media_headers(v,url)['Cookie']=='secret'
    assert 'Cookie' not in core.media_headers(v,'https://other.example/media.mp4')
    assert 'Range' not in core.media_headers(v,url)
    only_wrong=False; delay=0.2
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def do_GET(self):
            if self.path.startswith('/aweme/v1/web/aweme/detail/'):
                body=json.dumps({'aweme_detail':item('9999999999999999999' if 'wrong' in self.path else VID)}).encode()
                self.send_response(200);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(body)
            else:
                script="fetch('/aweme/v1/web/aweme/detail/?wrong=1');"
                if not only_wrong:script+=f"setTimeout(()=>fetch('/aweme/v1/web/aweme/detail/?target=1'),{int(delay*1000)})"
                body=('<html><script>'+script+'</script></html>').encode();self.send_response(200);self.send_header('Content-Type','text/html');self.end_headers();self.wfile.write(body)
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{server.server_port}/'
    try:
        result=asyncio.run(live_capture._capture(VID,root/'正常 浏览器',[],threading.Event(),lambda p:None,10,headless=True,test_url=url))
        assert result['id']==VID and result['source']=='浏览器实时捕获'
        only_wrong=True
        stop=threading.Event();timer=threading.Timer(2,stop.set);timer.start()
        try:asyncio.run(live_capture._capture(VID,root/'取消 浏览器',[],stop,lambda p:None,10,headless=True,test_url=url))
        except core.Paused:pass
        else:raise AssertionError('cancel ignored')
        finally:timer.cancel()
        try:asyncio.run(live_capture._capture(VID,root/'超时 浏览器',[],threading.Event(),lambda p:None,2,headless=True,test_url=url))
        except core.UserError as e:assert '超时' in str(e)
        else:raise AssertionError('wrong video accepted or timeout ignored')
    finally:server.shutdown()
    app=QApplication([]);app.setStyle('Fusion');common.DATA=root
    config={'save_dir':str(root/'视频'),'cache_dirs':[],'history':[],'capture_mode':'realtime','fluent_material':'none','fluent_theme':'light'}
    manager=UiManager(app,config)
    for style in ['classic','fluent']:
        w=manager.show(style);w.link.setText('https://www.douyin.com/video/'+VID);w._auto_timer.stop()
        with patch.object(live_capture,'capture_video',return_value=m):
            w.open_video();pump(app,lambda:w.job is None)
            assert w.media['id']==VID and w.start.isEnabled() and '实时捕获' in w.status.text()
            w.grab().save(str(root/(style+'.png')))
        w.close()
    print('PASS: real Edge response listener, delayed target after unrelated response, cancellation, timeout, header isolation, DASH exclusion, both UIs')

if __name__=='__main__':main()
