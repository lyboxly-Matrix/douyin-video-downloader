import os,sys,time,threading,tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import core,common
from PySide6.QtWidgets import QApplication
from app import UiManager

TARGET='7678291012724392571'
media={'id':TARGET,'title':'自动识别测试','author':'测试','duration':30,'variants':[{'width':1080,'height':1920,'size':1000,'codec':'H.264'}]}
def process_until(app,condition,timeout=3):
    end=time.monotonic()+timeout
    while not condition():
        app.processEvents();time.sleep(.01)
        if time.monotonic()>end:raise AssertionError('GUI operation timed out')

def main():
    folder=Path(os.environ.get('WAIT_TEST_OUTPUT',str(Path(__file__).parent/'auto-wait-check')));folder.mkdir(exist_ok=True)
    stop=threading.Event();calls=[]
    def delayed(text,extra,stop,emit):
        calls.append(text)
        if len(calls)<3:raise core.CacheMiss('not yet')
        return media
    with patch.object(core,'identify',delayed):
        assert core.wait_for_video(TARGET,[],stop,lambda p:None,interval=.01)==media
    assert calls==[TARGET]*3
    with patch.object(core,'identify',side_effect=core.CacheMiss('not yet')):
        try:core.wait_for_video(TARGET,[],stop,lambda p:None,timeout=.02,interval=.01)
        except core.UserError as e:assert '超时' in str(e)
        else:raise AssertionError('timeout not reported')
    def cancelled(*args):stop.set();raise core.CacheMiss('not yet')
    with patch.object(core,'identify',cancelled):
        started=time.monotonic()
        try:core.wait_for_video(TARGET,[],stop,lambda p:None,interval=2)
        except core.Paused:assert time.monotonic()-started<.2
        else:raise AssertionError('cancel ignored')
    app=QApplication([]);app.setStyle('Fusion')
    config={'save_dir':str(folder/'视频'),'cache_dirs':[],'history':[],'capture_mode':'cache','fluent_material':'none','fluent_theme':'light'}
    common.DATA=folder
    manager=UiManager(app,config)
    for style in ['classic','fluent']:
        w=manager.show(style);w.link.setText('https://www.douyin.com/video/'+TARGET);w._auto_timer.stop()
        launched=[];gate=threading.Event()
        def watch(vid,extra,stop,emit):
            assert vid==TARGET
            emit({'status':'等待播放目标视频，识别成功后会自动显示…'})
            while not gate.wait(.01):
                if stop.is_set():raise core.Paused('已停止等待')
            if stop.is_set():raise core.Paused('已停止等待')
            return media
        with patch.object(common,'wait_for_video',watch),patch.object(common.webbrowser,'open',side_effect=lambda url:launched.append(url) or True):
            w.open_video();process_until(app,lambda:len(launched)==1)
            assert w.pause.text()=='停止等待' and w.pause.isEnabled() and not w.link.isEnabled()
            w.grab().save(str(folder/(style+'-waiting.png')))
            gate.set();process_until(app,lambda:w.job is None)
            assert w.media['id']==TARGET and w.start.isEnabled() and w.pause.text()=='暂停'
            w.grab().save(str(folder/(style+'-identified.png')))
            gate.clear();w.open_video();process_until(app,lambda:len(launched)==2)
            w.stop_job();process_until(app,lambda:w.job is None)
            assert w.media is None and w.link.isEnabled() and w.status.text()=='已停止等待'
            gate.clear();w.open_video();process_until(app,lambda:len(launched)==3)
            w.close();process_until(app,lambda:w.job is None and not w.isVisible())
    w=manager.show('classic');w.link.setText('https://www.douyin.com/video/'+TARGET);w._auto_timer.stop()
    launch_started=threading.Event();release_launch=threading.Event();launch_done=threading.Event()
    def slow_browser(url):
        launch_started.set();release_launch.wait(2);launch_done.set();return True
    with patch.object(common,'wait_for_video',watch),patch.object(common.webbrowser,'open',slow_browser):
        gate.clear();w.open_video();process_until(app,launch_started.is_set)
        w.stop_job();process_until(app,lambda:w.job is None,timeout=.5)
        assert not launch_done.is_set() and w.link.isEnabled()
        release_launch.set();assert launch_done.wait(.5)
        w.close()
    print('PASS: delayed cache appearance, timeout, immediate cancellation; classic/fluent open -> wait -> identify, stop, close; slow browser does not block UI/cancel')
    # Real cache parsing confirms ID filtering independently of polling mocks.
    with patch.object(core,'roots',return_value=[Path('fixture')]),patch.object(core,'responses',return_value=iter([{'aweme_list':[{'aweme_id':'9999999999999999999','video':{} }]}])):
        try:core.identify(TARGET,[],threading.Event(),lambda p:None)
        except core.CacheMiss:pass
        else:raise AssertionError('unrelated video matched')
    print('PASS: unrelated cached video rejected')

if __name__=='__main__':main()
