import json,logging,os,sys,threading,time,webbrowser
from pathlib import Path
from PySide6.QtCore import Qt,QThread,Signal,QTimer,QUrl,QLockFile,QEvent,QObject,QPointF,QRectF
from PySide6.QtGui import QFont,QDesktopServices,QIcon,QColor,QPainter,QPen,QLinearGradient,QPainterPath,QCursor
from PySide6.QtWidgets import QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,QPushButton,QProgressBar,QComboBox,QFileDialog,QMessageBox,QTableWidget,QTableWidgetItem,QHeaderView,QDialog,QDialogButtonBox,QFrame,QSizePolicy,QAbstractItemView
import common
from common import ElideLabel,EdgeResizer,Behavior,load_config
import theme
from glass_button import GlassPill,draw_icon,icon_pixmap
from title_bar import TitleBar,WindowButton

STYLE=theme.app_stylesheet()


# ---------------------------------------------------------------- widgets (UI only)

class GlassCard(QFrame):
    def __init__(self,parent=None):
        super().__init__(parent);self.setObjectName('glassCard');self.setMouseTracking(True)
        self.lay=QVBoxLayout(self);self.lay.setContentsMargins(theme.CARD_PAD_H,theme.CARD_PAD_V,theme.CARD_PAD_H,theme.CARD_PAD_V);self.lay.setSpacing(theme.ROW_GAP)


class LiquidProgress(QProgressBar):
    """Gradient liquid bar: cyan→purple fill with a flowing sheen and a soft glow."""
    def __init__(self,parent=None):
        super().__init__(parent);self.setTextVisible(False);self.setFixedHeight(12)
        self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
        self._shown=0.0;self._t=0.0;self._timer=QTimer(self);self._timer.setInterval(16);self._timer.timeout.connect(self._tick)
        self.valueChanged.connect(lambda _v:self._kick())
    def _kick(self):
        if not self._timer.isActive():self._timer.start()
    def _frac(self):
        span=max(1,self.maximum()-self.minimum());return max(0.0,min(1.0,(self.value()-self.minimum())/span))
    def _tick(self):
        self._t+=0.016;target=self._frac();self._shown+=(target-self._shown)*0.18
        if abs(target-self._shown)<0.0008:self._shown=target
        flowing=0<target<1 or self._shown!=target
        self.update()
        if not flowing:self._timer.stop()
    def showEvent(self,e):super().showEvent(e);self._kick()
    def paintEvent(self,_e):
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing,True)
        h=6.0;r=QRectF(1,(self.height()-h)/2,self.width()-2,h);rad=h/2
        p.setPen(QPen(QColor(51,65,85,120),1.0));p.setBrush(QColor(7,13,24,200));p.drawRoundedRect(r,rad,rad)
        f=self._shown
        if f>0.002:
            w=max(h,r.width()*f);fr=QRectF(r.left(),r.top(),w,h)
            for i,a in enumerate((34,18)):
                k=2+i*2;p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor(99,102,241,a));p.drawRoundedRect(fr.adjusted(-k*0.6,-k*0.6,k*0.6,k*0.6),rad+k,rad+k)
            g=QLinearGradient(r.left(),0,r.right(),0)
            g.setColorAt(0.0,QColor(34,211,238));g.setColorAt(0.5,QColor(99,102,241));g.setColorAt(1.0,QColor(168,85,247))
            p.setBrush(g);p.drawRoundedRect(fr,rad,rad)
            path=QPainterPath();path.addRoundedRect(fr,rad,rad);p.save();p.setClipPath(path)
            s=QLinearGradient(0,fr.top(),0,fr.bottom());s.setColorAt(0.0,QColor(255,255,255,120));s.setColorAt(0.55,QColor(255,255,255,0))
            p.setBrush(s);p.drawRect(fr)
            if 0<self._frac()<1:  # flowing liquid highlight
                x=fr.left()+((self._t*0.6)%1.0)*(fr.width()+80)-40
                lg=QLinearGradient(x-40,0,x+40,0);lg.setColorAt(0,QColor(255,255,255,0));lg.setColorAt(0.5,QColor(255,255,255,90));lg.setColorAt(1,QColor(255,255,255,0))
                p.setBrush(lg);p.drawRect(fr)
            p.restore()
        p.end()


class GlassCombo(QComboBox):
    """Dark glass combo with a vector chevron."""
    def __init__(self,parent=None):
        super().__init__(parent);self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon);self.setMinimumContentsLength(8)
    def paintEvent(self,e):
        super().paintEvent(e);p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing,True)
        col=QColor(103,232,249) if self.isEnabled() and self.underMouse() else QColor(139,155,184,220 if self.isEnabled() else 90)
        draw_icon(p,'chevron_down',QPointF(self.width()-18,self.height()/2),15.0,col,weight=2.0);p.end()


class HistoryTable(QTableWidget):
    """Dark history table with an empty-state hint."""
    def paintEvent(self,e):
        super().paintEvent(e)
        if self.rowCount()==0:
            p=QPainter(self.viewport());p.setRenderHint(QPainter.RenderHint.Antialiasing,True)
            r=self.viewport().rect();c=QPointF(r.center().x(),r.center().y()-12)
            draw_icon(p,'clock',c,24.0,QColor(93,107,133),weight=1.6)
            p.setPen(QColor(93,107,133));p.drawText(QRectF(r.left(),c.y()+16,r.width(),22),int(Qt.AlignmentFlag.AlignCenter),'暂无下载记录');p.end()


def _fixed_label(text,name,parent=None):
    l=QLabel(text,parent);l.setObjectName(name);l.setSizePolicy(QSizePolicy.Policy.Fixed,QSizePolicy.Policy.Fixed);return l


class Window(Behavior,QMainWindow):
    """Classic dark liquid-glass window (behaviour lives in common.Behavior)."""
    def __init__(self,config=None):
        super().__init__();self.setWindowTitle('抖音视频下载器');self.resize(880,730)
        self.setWindowFlags(Qt.WindowType.Window|Qt.WindowType.FramelessWindowHint);self.setMouseTracking(True)
        self.job=None;self.media=None;self.last_path='';self.closing=False
        self.config=config if config is not None else load_config()
        self._build_ui()
        self.scan.clicked.connect(self.identify);self.link.returnPressed.connect(self.identify);self.paste.clicked.connect(self.paste_link);self.openvideo.clicked.connect(self.open_video);self.start.clicked.connect(self.start_download);self.pause.clicked.connect(self.stop_job);self.browse.clicked.connect(self.choose);self.folder.clicked.connect(self.open_folder);self.settings.clicked.connect(self.configure);self.table.cellDoubleClicked.connect(self.open_history);self.link.textChanged.connect(self.invalidate);self.setup_auto_identify();self.refresh_history()
        self.resizer=EdgeResizer(self);QApplication.instance().installEventFilter(self.resizer);self.link.setFocus()

    # ---- layout ----
    def _build_ui(self):
        chrome=QWidget();chrome.setObjectName('chromeRoot');chrome.setMouseTracking(True);self.chrome=chrome;self.setCentralWidget(chrome)
        cl=QVBoxLayout(chrome);cl.setContentsMargins(1,1,1,1);cl.setSpacing(0)
        self.title_bar=TitleBar('抖音视频下载器',self);self.title_bar.minimize_requested.connect(self.showMinimized);self.title_bar.maximize_requested.connect(self._toggle_maximize);self.title_bar.close_requested.connect(self.close);cl.addWidget(self.title_bar)
        self.btn_style=WindowButton('ui_switch',parent=self.title_bar);self.btn_style.setToolTip('切换到 Fluent 风格');self.btn_style.clicked.connect(self._switch_to_fluent)
        tl=self.title_bar.layout();tl.insertWidget(tl.indexOf(self.title_bar.btn_min)-1,self.btn_style)
        body=QWidget();body.setObjectName('body');body.setMouseTracking(True);cl.addWidget(body,1)
        layout=QVBoxLayout(body);m=theme.OUTER_MARGIN;layout.setContentsMargins(m,m-2,m,m);layout.setSpacing(theme.CARD_GAP)

        # card 1 — link
        c1=GlassCard();self.card_link=c1
        row=QHBoxLayout();row.setSpacing(theme.ROW_GAP);row.addWidget(_fixed_label('视频链接','sectionLabel'));row.addStretch(1)
        self.settings=GlassPill('设置','gear');row.addWidget(self.settings);c1.lay.addLayout(row)
        row=QHBoxLayout();row.setSpacing(theme.ROW_GAP)
        self.link=QLineEdit();self.link.setPlaceholderText('粘贴抖音链接');self.link.setClearButtonEnabled(True);self.link.addAction(icon_pixmap('link',16),QLineEdit.ActionPosition.LeadingPosition)
        self.link.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed);self.link.setMinimumWidth(160);row.addWidget(self.link,1)
        self.paste=GlassPill('粘贴','paste');row.addWidget(self.paste);self.openvideo=GlassPill('打开视频','play_rect');row.addWidget(self.openvideo);self.scan=GlassPill('识别','viewfinder');row.addWidget(self.scan);c1.lay.addLayout(row)
        self.hint=ElideLabel('打开视频后自动捕获；登录或验证请在捕获窗口完成。');self.hint.setObjectName('hint');c1.lay.addWidget(self.hint)
        layout.addWidget(c1)

        # card 2 — video, destination, progress, actions
        c2=GlassCard();self.card_video=c2
        self.title=ElideLabel('尚未识别视频');self.title.setObjectName('title');c2.lay.addWidget(self.title)
        row=QHBoxLayout();row.setSpacing(theme.ROW_GAP)
        self.info=ElideLabel('—');self.info.setObjectName('muted');row.addWidget(self.info,1)
        self.quality=GlassCombo();self.quality.setFixedWidth(280);self.quality.addItem('自动选择最高画质');self.quality.setEnabled(False);row.addWidget(self.quality);c2.lay.addLayout(row)
        row=QHBoxLayout();row.setSpacing(theme.ROW_GAP);lab=_fixed_label('保存到','fieldLabel');row.addWidget(lab)
        self.dest=QLineEdit(self.config['save_dir']);self.dest.addAction(icon_pixmap('folder',16),QLineEdit.ActionPosition.LeadingPosition);self.dest.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed);self.dest.setMinimumWidth(160);row.addWidget(self.dest,1)
        self.browse=GlassPill('选择','folder_plus');row.addWidget(self.browse);c2.lay.addLayout(row)
        c2.lay.addSpacing(2)
        self.bar=LiquidProgress();self.bar.setRange(0,100);self.bar.setValue(0);self.bar.setTextVisible(False);c2.lay.addWidget(self.bar)
        row=QHBoxLayout();row.setSpacing(theme.ROW_GAP)
        self.status=ElideLabel('就绪');self.status.setObjectName('status');row.addWidget(self.status,1)
        self.start=GlassPill('下载','download',primary=True,labels=('继续下载',));self.start.setEnabled(False);row.addWidget(self.start)
        self.pause=GlassPill('暂停','pause');self.pause.setEnabled(False);row.addWidget(self.pause)
        self.folder=GlassPill('打开文件夹','folder');row.addWidget(self.folder);c2.lay.addLayout(row)
        layout.addWidget(c2)

        # card 3 — history
        c3=GlassCard();self.card_history=c3
        row=QHBoxLayout();row.setSpacing(theme.ROW_GAP);row.addWidget(_fixed_label('下载记录','sectionLabel'));row.addStretch(1);note=_fixed_label('双击打开视频','hint');row.addWidget(note);c3.lay.addLayout(row)
        self.table=HistoryTable(0,3);self.table.setHorizontalHeaderLabels(['视频','画质','完成时间']);self.table.verticalHeader().hide();self.table.setShowGrid(False);self.table.setSelectionBehavior(QTableWidget.SelectRows);self.table.setEditTriggers(QTableWidget.NoEditTriggers);self.table.horizontalHeader().setSectionResizeMode(0,QHeaderView.Stretch);self.table.setColumnWidth(1,110);self.table.setColumnWidth(2,130)
        self.table.horizontalHeader().setSectionResizeMode(1,QHeaderView.Fixed);self.table.horizontalHeader().setSectionResizeMode(2,QHeaderView.Fixed);self.table.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter);self.table.horizontalHeader().setHighlightSections(False);self.table.horizontalHeader().setFixedHeight(34)
        self.table.verticalHeader().setDefaultSectionSize(38);self.table.setAlternatingRowColors(True);self.table.setWordWrap(False);self.table.setTextElideMode(Qt.TextElideMode.ElideRight);self.table.setFocusPolicy(Qt.FocusPolicy.NoFocus);self.table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff);self.table.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel);self.table.setMinimumHeight(118);self.table.setCursor(Qt.CursorShape.PointingHandCursor)
        c3.lay.addWidget(self.table,1);layout.addWidget(c3,1)
        # never let the layout squeeze widgets on top of each other
        ms=chrome.minimumSizeHint();self.setMinimumSize(max(720,ms.width()),max(620,ms.height()))

    # ---- frameless window chrome ----
    def _toggle_maximize(self):
        if self.isMaximized():self.showNormal()
        else:self.showMaximized()
    def changeEvent(self,event):
        super().changeEvent(event)
        if event.type()==QEvent.Type.WindowStateChange and hasattr(self,'title_bar'):
            mx=self.isMaximized();self.title_bar.set_maximized_state(mx);self.chrome.setProperty('maximized',mx);self.chrome.style().unpolish(self.chrome);self.chrome.style().polish(self.chrome)

    # ---- behaviour: shared in common.Behavior ----
    def _busy_widgets(self):return [self.link,self.paste,self.scan,self.openvideo,self.dest,self.browse,self.settings]
    def _switch_to_fluent(self):
        if self.request_style:self.request_style(self,'fluent')
    def configure(self):
        d=QDialog(self);d.setWindowTitle('设置');d.resize(570,210);l=QVBoxLayout(d);l.setContentsMargins(20,18,20,16);l.setSpacing(12)
        mode=QComboBox();mode.addItem('浏览器实时捕获（推荐）','realtime');mode.addItem('系统浏览器缓存','cache');mode.setCurrentIndex(1 if self.config.get('capture_mode')=='cache' else 0)
        row=QHBoxLayout();row.addWidget(QLabel('打开视频的方式'));row.addWidget(mode,1);l.addLayout(row)
        l.addWidget(QLabel('额外缓存目录（默认自动查找 Edge、Chrome、Codex）'));row=QHBoxLayout();row.setSpacing(theme.ROW_GAP);edit=QLineEdit(';'.join(self.config['cache_dirs']));row.addWidget(edit);b=GlassPill('选择','folder_plus');row.addWidget(b);l.addLayout(row)
        def select():
            p=QFileDialog.getExistingDirectory(d,'选择 Cache_Data 目录')
            if p:edit.setText(';'.join(filter(None,[edit.text(),p])))
        b.clicked.connect(select);buttons=QDialogButtonBox(QDialogButtonBox.Save|QDialogButtonBox.Cancel);buttons.button(QDialogButtonBox.Save).setText('保存');buttons.button(QDialogButtonBox.Cancel).setText('取消');buttons.accepted.connect(d.accept);buttons.rejected.connect(d.reject);l.addWidget(buttons)
        if d.exec():self.config['capture_mode']=mode.currentData();self.config['cache_dirs']=[p.strip() for p in edit.text().split(';') if p.strip()];self.save()

class UiManager:
    """Owns the single visible window and swaps classic <-> Fluent live (no restart)."""
    def __init__(self,app,config):
        self.app=app;self.config=config;self.window=None
        self.base_palette=app.palette();self.icon=QIcon(str(Path(__file__).resolve().parent/'app.ico'))
    def style(self):return 'fluent' if self.config.get('ui_style')=='fluent' else 'classic'
    def _apply_app_style(self,style):
        if style=='classic':self.app.setPalette(self.base_palette);self.app.setStyleSheet(STYLE)
        # Fluent installs its own palette + stylesheet in FluentWindow.apply_look()
    def create(self,style):
        self._apply_app_style(style)
        if style=='fluent':
            from ui_fluent import FluentWindow
            w=FluentWindow(self.config,self.base_palette)
        else:w=Window(self.config)
        w.setWindowIcon(self.icon);w.request_style=self.switch;self.window=w;return w
    def show(self,style=None):
        w=self.create(style or self.style());w.show();return w
    def switch(self,old,style):
        if style not in ('classic','fluent'):return False
        if old.job is not None:
            old.notify('正在识别或下载，完成或暂停后再切换界面。');return False
        if old is not self.window:return False
        state=old.export_state();self.config['ui_style']=style
        geo=old.geometry();maxed=old.isMaximized()
        try:old.save()
        except OSError:logging.exception('Settings save failed')
        old.hide()
        if getattr(old,'resizer',None) is not None:old.resizer.release();self.app.removeEventFilter(old.resizer)
        new=self.create(style);new.import_state(state)
        new.resize(max(new.minimumWidth(),new.width()),max(new.minimumHeight(),new.height()))
        r=new.frameGeometry();r.moveCenter(geo.center());new.move(r.topLeft())
        new.showMaximized() if maxed else new.show()
        new.raise_();new.activateWindow()
        old.closeEvent=lambda e:e.accept();old.close();old.deleteLater()
        return True

def main():
    if '--capture-selftest' in sys.argv:
        from capture_check import main as capture_check
        return capture_check()
    common.initialize()
    app=QApplication(sys.argv);app.setApplicationName('抖音视频下载器');app.setFont(QFont('Microsoft YaHei UI',9));app.setStyle('Fusion');app.setStyleSheet(STYLE)
    lock=QLockFile(str(common.DATA/'运行.lock'));lock.setStaleLockTime(0)
    if not lock.tryLock(100):QMessageBox.information(None,'抖音视频下载器','程序已在运行。');return 0
    config=load_config();style=None
    for a in sys.argv[1:]:
        if a.startswith('--ui='):style=a[5:]   # one-off override, not persisted
    ui=UiManager(app,config);w=ui.show(style if style in ('classic','fluent') else None);app._ui=ui
    if '--selftest' in sys.argv:
        from selftest import run
        QTimer.singleShot(100,lambda:run(app,ui.window))
    return app.exec()
if __name__=='__main__':sys.exit(main())
