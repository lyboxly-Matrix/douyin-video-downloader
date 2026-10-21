from __future__ import annotations
import concurrent.futures as cf
import gzip, hashlib, json, os, re, shutil, struct, threading, time, zlib
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
import brotli, requests
from shared_cache import read_shared

class UserError(Exception): pass
class Paused(UserError): pass
class CacheMiss(UserError): pass

def atomic(path, value):
    p=path.with_suffix('.tmp')
    p.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf8')
    os.replace(p,path)

def video_id(text):
    m=re.search(r'(?:modal_id=|/video/|/share/video/)(\d{15,22})',text)
    if m:return m[1]
    if re.fullmatch(r'\d{15,22}',text.strip()):return text.strip()
    m=re.search(r'https?://v\.douyin\.com/[A-Za-z0-9_-]+/?',text)
    if m:
        s=requests.Session();s.trust_env=False
        with s.get(m[0],timeout=(8,15),stream=True) as r:
            r.raise_for_status()
            found=re.search(r'(?:modal_id=|/video/|/share/video/)(\d{15,22})',r.url)
            if found:return found[1]
            raise UserError('短链接未能展开，请从浏览器地址栏复制视频链接。')
    raise UserError('请粘贴含视频的抖音链接，或视频 ID。')

def roots(extra=()):
    roaming=Path(os.environ.get('APPDATA',''));local=Path(os.environ.get('LOCALAPPDATA',''))
    codex=roaming/'Codex/web/Codex'
    bases=[codex/'Default/Partitions/codex-browser-app',codex/'codex-browser-app']
    for browser in [local/'Microsoft/Edge/User Data',local/'Google/Chrome/User Data']:
        if browser.exists():bases += [p for p in browser.iterdir() if p.name=='Default' or p.name.startswith('Profile ')]
    found=[]
    for base in [*map(Path,extra),*bases]:
        for p in [base,base/'Cache/Cache_Data',base/'Cache']:
            if (p/'data_1').is_file() and p not in found:found.append(p)
    return found

def responses(folder, stop):
    buffers={}
    def block(addr,length):
        if not addr&0x80000000 or length<=0 or length>16*1024*1024:return b''
        kind=(addr>>28)&7
        if kind==0:return read_shared(folder/f'f_{addr&0xfffffff:06x}',length)
        unit={1:36,2:256,3:1024,4:4096}.get(kind)
        if not unit:return b''
        number=(addr>>16)&255
        if number not in buffers:buffers[number]=read_shared(folder/f'data_{number}',128*1024*1024)
        start=8192+(addr&65535)*unit
        return buffers[number][start:start+length]
    data=read_shared(folder/'data_1',128*1024*1024);buffers[1]=data
    if len(data)<8192 or struct.unpack_from('<I',data)[0]!=0xc104cac3:return
    for off in range(8192,len(data)-96,256):
        if stop.is_set():raise Paused('已停止识别')
        try:
            if struct.unpack_from('<i',data,off+20)[0]!=0:continue
            kl,ka=struct.unpack_from('<iI',data,off+32)
            if not 1<=kl<=16384:continue
            key=(block(ka,kl) if ka else data[off+96:off+96+min(kl,927)]).decode('utf8','replace')
            if not re.search(r'https://(?:www(?:-hj)?\.)?douyin\.com/aweme/v1/web/aweme/(?:detail|post)/',key):continue
            sizes=struct.unpack_from('<4i',data,off+40);addrs=struct.unpack_from('<4I',data,off+56)
            headers=block(addrs[0],sizes[0]).lower();body=block(addrs[1],sizes[1])
            if b'content-encoding:br' in headers:body=brotli.decompress(body)
            elif b'content-encoding:gzip' in headers:body=gzip.decompress(body)
            elif b'content-encoding:deflate' in headers:body=zlib.decompress(body)
            yield json.loads(body)
        except (OSError,ValueError,struct.error,brotli.error,zlib.error):continue

def identify(text, extra, stop, emit):
    vid=video_id(text); folders=roots(extra)
    if not folders:raise CacheMiss('未找到浏览器缓存。请先用 Edge、Chrome 或 Codex 浏览器播放视频。')
    matches=[];locked=0
    for i,folder in enumerate(folders):
        emit({'status':f'读取播放缓存 {i+1}/{len(folders)}…'})
        try:
            for data in responses(folder,stop):
                items=data.get('aweme_list',[])
                if isinstance(data.get('aweme_detail'),dict):items=[data['aweme_detail'],*items]
                for item in items:
                    if str(item.get('aweme_id'))!=vid:continue
                    media=media_from_item(item,vid,str(folder))
                    if media:matches.append(media)
        except OSError:locked+=1
    if not matches:raise CacheMiss('缓存中没有这个视频。点“打开视频”后会自动等待识别；若仍无结果，在设置中指定浏览器缓存。'+('部分缓存无法读取。' if locked else ''))
    # Most recently written cache is preferred; never associate a different ID.
    return matches[-1]

def media_from_item(item,vid,source='浏览器实时捕获'):
    if not isinstance(item,dict) or str(item.get('aweme_id'))!=str(vid):return None
    v=item.get('video',{});variants=[]
    if not isinstance(v,dict):return None
    for b in v.get('bit_rate',[]):
        if not isinstance(b,dict):continue
        p=b.get('play_addr') or {};urls=[u for u in p.get('url_list',[]) if isinstance(u,str) and urlsplit(u).scheme in ('http','https')]
        if b.get('format','mp4')!='mp4' or not urls or not isinstance(p.get('data_size'),int) or p['data_size']<=0:continue
        variants.append({'urls':urls,'size':p['data_size'],'md5':p.get('file_hash',''),'width':p.get('width',v.get('width',0)),'height':p.get('height',v.get('height',0)),'bitrate':b.get('bit_rate',0),'codec':'H.265' if b.get('is_h265') else 'H.264'})
    if not variants:return None
    unique={(x['width'],x['height'],x['bitrate'],x['codec']):x for x in variants}
    variants=sorted(unique.values(),key=lambda x:(x['width']*x['height'],x['bitrate']),reverse=True)
    return {'id':str(vid),'title':item.get('desc') or f'抖音视频 {vid}','author':(item.get('author') or {}).get('nickname',''),'duration':v.get('duration',0)/1000,'variants':variants,'source':source}

def media_from_response(data,vid):
    if not isinstance(data,dict):return None
    entries=data.get('aweme_list') or []
    items=[data.get('aweme_detail'),*(entries if isinstance(entries,list) else [])]
    for item in items:
        media=media_from_item(item,vid)
        if media:return media
    return None

def media_headers(variant,url):
    # Credentials belong only to the exact captured media request; never to alternate URLs.
    headers={'Referer':'https://www.douyin.com/','User-Agent':'Mozilla/5.0'}
    allowed={'user-agent','referer','origin','cookie','authorization'}
    for key,value in variant.get('request_headers',{}).get(url,{}).items():
        if key.lower() in allowed and '\r' not in value and '\n' not in value:headers[key]=value
    return headers

def wait_for_video(vid,extra,stop,emit,timeout=300,interval=2):
    deadline=time.monotonic()+timeout
    while True:
        if stop.is_set():raise Paused('已停止等待')
        try:
            media=identify(vid,extra,stop,lambda p:None)
            if stop.is_set():raise Paused('已停止等待')
            return media
        except CacheMiss:
            remaining=deadline-time.monotonic()
            if remaining<=0:raise UserError('等待超时。请确认目标视频能播放，或在设置中添加缓存目录，再点“打开视频”。')
            emit({'status':'等待播放目标视频，识别成功后会自动显示…'})
            if stop.wait(min(interval,remaining)):raise Paused('已停止等待')

def filename(media,variant):
    title=re.sub(r'[<>:"/\\|?*\x00-\x1f]','_',media['title']).split('#')[0].strip(' .')[:65] or '抖音视频'
    if title.upper().split('.')[0] in {'CON','PRN','AUX','NUL',*[f'COM{i}' for i in range(10)],*[f'LPT{i}' for i in range(10)]}:title='视频_'+title
    return f"{title}_{variant['width']}x{variant['height']}_{media['id']}.mp4"

def hash_file(path):
    h=hashlib.md5()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
    return h.hexdigest()

def download(media,variant,dest,stop,emit):
    dest=Path(dest);dest.mkdir(parents=True,exist_ok=True)
    final=dest/filename(media,variant);size=int(variant['size']); md5=variant.get('md5','')
    if final.exists():
        if final.stat().st_size==size and md5 and hash_file(final)==md5:return str(final)
        raise UserError('同名文件已存在且校验不匹配，请选择其他保存目录。')
    work=dest/'.抖音下载临时'/f"{media['id']}_{size}";work.mkdir(parents=True,exist_ok=True)
    chunk=1024*1024;count=(size+chunk-1)//chunk; manifest=work/'进度.json'
    state={'size':size,'md5':md5,'done':{}}
    if manifest.exists():
        try:
            saved=json.loads(manifest.read_text(encoding='utf8'))
            if saved['size']!=size or saved['md5']!=md5:raise UserError('续传记录与当前画质不匹配。')
            state=saved
        except (ValueError,KeyError):raise UserError('续传记录损坏，请选择其他保存目录。')
    for k,digest in list(state['done'].items()):
        p=work/f'{int(k):04}.part'
        if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest()!=digest:del state['done'][k]
    done_bytes=sum(min(chunk,size-int(k)*chunk) for k in state['done'])
    if shutil.disk_usage(dest).free < (size-done_bytes)+size+32*1024*1024:raise UserError('保存位置空间不足。')
    atomic(manifest,state);lock=threading.Lock();started=time.monotonic();initial=done_bytes
    def get(i):
        nonlocal done_bytes
        if str(i) in state['done']:return
        start=i*chunk;end=min(size,start+chunk)-1
        s=requests.Session();s.trust_env=False
        try:
            for attempt in range(6):
                if stop.is_set():raise Paused('已暂停，可继续下载')
                try:
                    url=variant['urls'][attempt%len(variant['urls'])]
                    if urlsplit(url).scheme not in ('https','http'):raise UserError('无效媒体地址')
                    headers=media_headers(variant,url);headers.update({'Range':f'bytes={start}-{end}','Accept-Encoding':'identity'})
                    with s.get(url,headers=headers,stream=True,timeout=(8,12)) as r:
                        r.raise_for_status()
                        if r.status_code!=206 or r.headers.get('Content-Range')!=f'bytes {start}-{end}/{size}':raise UserError('服务器未返回正确分段，已停止以避免损坏文件。')
                        buf=bytearray()
                        for b in r.iter_content(65536):
                            if stop.is_set():raise Paused('已暂停，可继续下载')
                            buf.extend(b)
                            if len(buf)>end-start+1:raise UserError('服务器返回的数据超出分段范围。')
                        if len(buf)!=end-start+1:raise requests.ConnectionError('分段不完整')
                    (work/f'{i:04}.part').write_bytes(buf)
                    with lock:
                        state['done'][str(i)]=hashlib.sha256(buf).hexdigest();done_bytes+=len(buf);atomic(manifest,state)
                        speed=(done_bytes-initial)/max(.01,time.monotonic()-started)
                        emit({'percent':int(done_bytes*100/size),'status':f'{done_bytes/1048576:.1f} / {size/1048576:.1f} MB · {speed/1048576:.1f} MB/s'})
                    return
                except Paused:raise
                except (requests.RequestException,UserError) as e:
                    if attempt==5:
                        if isinstance(e,requests.HTTPError) and e.response.status_code in (401,403,404):raise UserError('播放地址已过期。重新播放并识别后可继续下载。') from e
                        raise UserError(f'分段下载失败：{e}。已完成部分保留。') from e
                    if stop.wait(min(attempt+1,3)):raise Paused('已暂停，可继续下载')
        finally:s.close()
    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        futures=[ex.submit(get,i) for i in range(count) if str(i) not in state['done']]
        try:
            for f in cf.as_completed(futures):f.result()
        except Exception:
            stop.set()
            for f in futures:f.cancel()
            raise
    if stop.is_set():raise Paused('已暂停，可继续下载')
    emit({'status':'校验文件…','percent':99});joined=work/'完整.mp4';digest=hashlib.md5()
    with joined.open('wb') as f:
        for i in range(count):
            if stop.is_set():raise Paused('已暂停，可继续下载')
            b=(work/f'{i:04}.part').read_bytes();f.write(b);digest.update(b)
    if joined.stat().st_size!=size or (md5 and digest.hexdigest()!=md5):raise UserError('文件校验失败，未发布视频。请重新识别后重试。')
    if final.exists():raise UserError('目标文件已出现，未覆盖。')
    joined.rename(final)
    # Delete only this validated job's generated blocks, retain the receipt.
    for i in range(count):(work/f'{i:04}.part').unlink(missing_ok=True)
    atomic(manifest,{'size':size,'md5':md5,'done':{},'completed':str(final)})
    return str(final)
