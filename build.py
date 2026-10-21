import os,sys
from pathlib import Path
import PyInstaller.__main__
root=Path(__file__).resolve().parent
build=root.parent/'exe-build'
windows=Path(os.environ.get('WINDIR','C:/Windows'))
os.environ['PATH']=os.pathsep.join([str(Path(sys.executable).parent),str(windows/'System32'),str(windows)])
for key in ['PYTHONPATH','QT_PLUGIN_PATH','QML2_IMPORT_PATH']:os.environ.pop(key,None)
os.environ['PYINSTALLER_CONFIG_DIR']=str(build/'config')
PyInstaller.__main__.run([
    '--noconfirm','--clean','--onefile','--windowed','--name','抖音视频下载器',
    '--icon',str(root/'app.ico'),'--add-data',str(root/'app.ico')+';.','--add-data',str(root/'licenses')+';licenses',
    '--collect-data','playwright',
    '--exclude-module','numpy','--exclude-module','av','--exclude-module','tkinter',
    '--exclude-module','matplotlib','--exclude-module','scipy','--exclude-module','pandas',
    '--exclude-module','PySide6.QtWebEngineCore','--exclude-module','PySide6.QtQml','--exclude-module','PySide6.QtQuick',
    '--distpath',str(build/'dist'),'--workpath',str(build/'temp'),'--specpath',str(build),str(root/'app.py')])
