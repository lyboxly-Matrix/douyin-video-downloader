# -*- coding: utf-8 -*-
"""Shared, UI-independent pieces used by both the classic (liquid glass) and the Fluent window.

Behavior is a mixin holding every download/history/settings action. A window that mixes it
in only has to provide the same widget attributes (link, paste, scan, openvideo, dest, browse,
quality, title, info, status, bar, start, pause, folder, table) and _busy_widgets().
"""
import json,logging,os,re,sys,threading,time,webbrowser
from pathlib import Path
from PySide6.QtCore import Qt,QThread,Signal,QUrl,QEvent,QObject,QTimer
from PySide6.QtGui import QDesktopServices,QCursor
from PySide6.QtWidgets import QApplication,QWidget,QLabel,QFileDialog,QTableWidgetItem,QSizePolicy
from core import identify,download,video_id,wait_for_video,atomic,Paused,UserError

BASE=Path(sys.executable).resolve().parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parent
DATA=BASE/'抖音下载器数据'
RES=Path(getattr(sys,'_MEIPASS',Path(__file__).resolve().parent))
def initialize():
    global DATA
    try:DATA.mkdir(exist_ok=True);p=DATA/'.write-check';p.write_text('');p.unlink()
    except OSError:
        DATA=Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'DouyinCacheDownloader';DATA.mkdir(parents=True,exist_ok=True)
    logging.basicConfig(filename=DATA/'运行.log',encoding='utf8',level=logging.INFO,format='%(asctime)s %(levelname)s %(message)s')

def load_config():
    config={'save_dir':str(BASE/'视频'),'cache_dirs':[],'history':[],'capture_mode':'realtime'}
    p=DATA/'设置.json'
    if p.exists():
        try:config.update(json.loads(p.read_text(encoding='utf8')))
        except (OSError,ValueError):logging.exception('Settings unreadable')
    return config

class Job(QThread):
    result=Signal(object);error=Signal(str,bool);progress=Signal(dict)
    def __init__(self,fn):super().__init__();self.fn=fn;self.stop=threading.Event()
    def run(self):
        try:self.result.emit(self.fn(self.stop,self.progress.emit))
        except Paused as e:self.error.emit(str(e),True)
        except Exception as e:logging.exception('Job failed');self.error.emit(str(e) if isinstance(e,UserError) else f'未能完成：{str(e)[:160]}',False)


class ElideLabel(QLabel):
    """Single-line label that elides long text and shows the full text as tooltip."""
    def __init__(self,text='',mode=Qt.TextElideMode.ElideRight,parent=None):
        super().__init__(parent);self._full='';self._mode=mode
        self.setWordWrap(False);self.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed);self.setMinimumWidth(40)
        self.setText(text)
    def setText(self,text):
        self._full=text or '';self._apply()
    def text(self):return self._full
    def _apply(self):
        fm=self.fontMetrics();shown=fm.elidedText(self._full,self._mode,max(10,self.width()-2))
        QLabel.setText(self,shown);self.setToolTip(self._full if shown!=self._full else '')
    def resizeEvent(self,e):super().resizeEvent(e);self._apply()
    def changeEvent(self,e):
        super().changeEvent(e)
        if e.type() in (QEvent.Type.FontChange,QEvent.Type.StyleChange):self._apply()


class EdgeResizer(QObject):
    """Edge/corner resize for the frameless window (native system resize)."""
    MARGIN=6
    def __init__(self,window):
        super().__init__(window);self.w=window;self._cursor=False
    def edges(self,gp):
        w=self.w
        if w.isMaximized() or w.isFullScreen():return Qt.Edge(0)
        g=w.frameGeometry();x=gp.x()-g.x();y=gp.y()-g.y();m=self.MARGIN;e=Qt.Edge(0)
        if not(-1<=x<=g.width() and -1<=y<=g.height()):return e
        if x<=m:e|=Qt.Edge.LeftEdge
        if x>=g.width()-m-1:e|=Qt.Edge.RightEdge
        if y<=m:e|=Qt.Edge.TopEdge
        if y>=g.height()-m-1:e|=Qt.Edge.BottomEdge
        return e
    @staticmethod
    def shape(e):
        L,R,T,B=Qt.Edge.LeftEdge,Qt.Edge.RightEdge,Qt.Edge.TopEdge,Qt.Edge.BottomEdge
        if (e&T and e&L) or (e&B and e&R):return Qt.CursorShape.SizeFDiagCursor
        if (e&T and e&R) or (e&B and e&L):return Qt.CursorShape.SizeBDiagCursor
        if e&L or e&R:return Qt.CursorShape.SizeHorCursor
        return Qt.CursorShape.SizeVerCursor
    def _set_cursor(self,e):
        if e:
            shape=self.shape(e)
            if self._cursor:QApplication.changeOverrideCursor(QCursor(shape))
            else:QApplication.setOverrideCursor(QCursor(shape));self._cursor=True
        elif self._cursor:QApplication.restoreOverrideCursor();self._cursor=False
    def release(self):self._set_cursor(Qt.Edge(0))
    def eventFilter(self,obj,ev):
        t=ev.type()
        if t in (QEvent.Type.MouseMove,QEvent.Type.MouseButtonPress) and isinstance(obj,QWidget) and obj.window() is self.w:
            if t==QEvent.Type.MouseMove and ev.buttons()!=Qt.MouseButton.NoButton:return False
            e=self.edges(ev.globalPosition().toPoint())
            if t==QEvent.Type.MouseMove:self._set_cursor(e)
            elif e and ev.button()==Qt.MouseButton.LeftButton and self.w.windowHandle() is not None:
                self._set_cursor(Qt.Edge(0))
                if self.w.windowHandle().startSystemResize(e):return True
        elif t==QEvent.Type.Leave and obj is self.w:self._set_cursor(Qt.Edge(0))
        return False


class Behavior:
    """Download / history / settings behaviour shared by every UI style (moved verbatim from the classic Window)."""
    request_style=None   # set by the UI manager: callable(window, style) -> bool

    def _busy_widgets(self):return []
    def notify(self,message):self.status.setText(message)
    def save(self):self.config['save_dir']=self.dest.text();atomic(DATA/'设置.json',self.config)
    def invalidate(self):
        self.media=None;self.start.setEnabled(False);self.quality.setEnabled(False);self.title.setText('尚未识别视频');self.info.setText('—')
    # auto-recognise a pasted/typed Douyin link (600 ms debounce); the 识别 button stays for manual retry
    AUTO_RE=re.compile(r'https?://(?:[\w-]+\.)*(?:douyin\.com|iesdouyin\.com)(?:/[^\s<>"\'()\u3000-\u303f\uff00-\uffef\u201c\u201d]*)?',re.I)
    def setup_auto_identify(self):
        self._auto_last=None;self._auto_timer=QTimer(self);self._auto_timer.setSingleShot(True);self._auto_timer.setInterval(600)
        self._auto_timer.timeout.connect(self._auto_identify);self.link.textChanged.connect(lambda _t:self._auto_timer.start())
    def _auto_identify(self):
        m=self.AUTO_RE.search(self.link.text())
        if not m or self.job is not None or self.closing:return
        url=m.group(0).rstrip('.,;:!?')
        if url==self._auto_last:return
        self._auto_last=url;self.identify()
    def paste_link(self):self.link.setText(QApplication.clipboard().text().strip())
    def open_video(self):
        if self.job is not None:return
        self._auto_timer.stop()
        text=self.link.text()
        extra=list(self.config['cache_dirs']);self.invalidate();self.bar.setValue(0)
        def watch(stop,emit):
            vid=video_id(text)
            if stop.is_set():raise Paused('已停止等待')
            if self.config.get('capture_mode','realtime')=='realtime':
                from live_capture import capture_video
                return capture_video(vid,DATA/'捕获浏览器',extra,stop,emit)
            def launch():
                try:webbrowser.open(f'https://www.douyin.com/video/{vid}')
                except Exception:logging.exception('Browser launch failed')
            threading.Thread(target=launch,daemon=True).start()
            return wait_for_video(vid,extra,stop,emit)
        self.status.setText('正在打开视频并等待识别…')
        self.run_job(watch,self.identified,kind='watch')
    def busy(self,on):
        for w in self._busy_widgets():w.setEnabled(not on)
        self.start.setEnabled(not on and self.media is not None);self.quality.setEnabled(not on and self.media is not None);self.pause.setEnabled(on)
        self.pause.setText('停止等待' if on and getattr(self,'_job_kind','')=='watch' else '暂停')
    def run_job(self,fn,callback,kind='identify'):
        if self.job is not None:return
        self._job_kind=kind
        self.busy(True);self.job=Job(fn);job=self.job
        job.progress.connect(self.progress);job.result.connect(callback);job.error.connect(self.error);job.finished.connect(self.finished);job.start()
    def progress(self,p):
        if 'status' in p:self.status.setText(p['status'])
        if 'percent' in p:self.bar.setValue(p['percent'])
    def finished(self):
        job=self.job;self.job=None;self.busy(False)
        if job:job.deleteLater()
        if self.closing:self.close()
    def error(self,message,paused):self.status.setText(message);self.start.setText('继续下载' if paused and self.media and getattr(self,'_job_kind','')=='download' else '下载')
    def identify(self):
        text=self.link.text();extra=list(self.config['cache_dirs'])
        self.run_job(lambda stop,emit:identify(text,extra,stop,emit),self.identified)
    def identified(self,m):
        self.media=m;self.title.setText(m['title'].split('#')[0].strip());self.info.setText(f"{m['author']} · {int(m['duration'])//60:02}:{int(m['duration'])%60:02}");self.quality.clear()
        for v in m['variants']:self.quality.addItem(f"{v['width']} × {v['height']} · {v['size']/1048576:.1f} MB · {v['codec']}")
        self.status.setText('识别成功 · '+('实时捕获' if m.get('source')=='浏览器实时捕获' else '播放缓存'));self.start.setText('下载');self.bar.setValue(0)
    def start_download(self):
        if not self.media:return
        m=self.media;v=m['variants'][self.quality.currentIndex()];dest=self.dest.text().strip()
        if not dest:self.status.setText('请选择保存目录');return
        self.save();self.run_job(lambda stop,emit:download(m,v,dest,stop,emit),lambda p:self.downloaded(p,m,v),kind='download')
    def downloaded(self,path,m,v):
        self.last_path=path;self.bar.setValue(100);self.status.setText('下载完成 · 文件校验通过');self.start.setText('下载')
        history=self.config['history'];history[:]=[r for r in history if r['path']!=path];history.insert(0,{'title':m['title'].split('#')[0].strip(),'quality':f"{v['width']} × {v['height']}",'time':time.strftime('%m-%d %H:%M'),'path':path});self.config['history']=history[:200];self.save();self.refresh_history()
    def refresh_history(self):
        records=self.config['history'];self.table.setRowCount(len(records))
        for i,r in enumerate(records):
            for j,k in enumerate(['title','quality','time']):
                item=QTableWidgetItem(r[k]);item.setToolTip(f"{r['title']}\n{r['path']}" if j==0 else r['path']);self.table.setItem(i,j,item)
        self.history_refreshed()
    def history_refreshed(self):pass
    def open_history(self,row,col):
        p=Path(self.config['history'][row]['path'])
        if p.is_file():QDesktopServices.openUrl(QUrl.fromLocalFile(str(p)))
        else:self.status.setText('文件已移动或不存在。')
    def stop_job(self):
        if self.job:self.job.stop.set();self.pause.setEnabled(False);self.status.setText('正在停止…')
    def choose(self):
        p=QFileDialog.getExistingDirectory(self,'保存位置',self.dest.text())
        if p:self.dest.setText(p);self.save()
    def open_folder(self):
        p=Path(self.last_path).parent if self.last_path else Path(self.dest.text())
        if p.exists():QDesktopServices.openUrl(QUrl.fromLocalFile(str(p)))
        else:self.status.setText('保存目录尚未创建。')
    def set_cache_dirs(self,text):
        """Same semantics as the classic settings dialog: ';'-separated list, blanks dropped."""
        self.config['cache_dirs']=[p.strip() for p in text.split(';') if p.strip()];self.save()

    # ---- UI switching support ----
    def export_state(self):
        return {'link':self.link.text(),'media':self.media,'quality':self.quality.currentIndex(),'dest':self.dest.text(),'last_path':self.last_path,
                'status':self.status.text(),'percent':self.bar.value(),'start_text':self.start.text()}
    def import_state(self,s):
        self.link.setText(s['link']);self.dest.setText(s['dest'])
        if s['media']:
            self.identified(s['media'])
            if 0<=s['quality']<self.quality.count():self.quality.setCurrentIndex(s['quality'])
        self.busy(False);self.last_path=s['last_path'];self.status.setText(s['status']);self.bar.setValue(s['percent']);self.start.setText(s['start_text'])
    def closeEvent(self,event):
        if self.job:self.closing=True;self.stop_job();event.ignore();return
        try:self.save()
        except OSError:logging.exception('Settings save failed')
        if getattr(self,'resizer',None) is not None:self.resizer.release()
        event.accept()
