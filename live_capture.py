"""Owned Edge/Chrome session: capture only target Douyin responses, without a proxy."""
import asyncio,logging,os,time
from pathlib import Path
from urllib.parse import urlsplit
from core import CacheMiss,Paused,UserError,identify,media_from_response

def browser_channel():
    candidates=[('msedge',Path(os.environ.get('PROGRAMFILES(X86)','C:/Program Files (x86)'))/'Microsoft/Edge/Application/msedge.exe'),
                ('msedge',Path(os.environ.get('PROGRAMFILES','C:/Program Files'))/'Microsoft/Edge/Application/msedge.exe'),
                ('chrome',Path(os.environ.get('PROGRAMFILES','C:/Program Files'))/'Google/Chrome/Application/chrome.exe'),
                ('chrome',Path(os.environ.get('LOCALAPPDATA',''))/'Google/Chrome/Application/chrome.exe')]
    return next((channel for channel,path in candidates if path.is_file()),None)

async def _capture(vid,profile_dir,extra,stop,emit,timeout,headless=False,test_url=None):
    from playwright.async_api import async_playwright,Error as BrowserError
    channel=browser_channel()
    if channel is None:raise UserError('实时捕获需要安装 Edge 或 Chrome。可在设置中切换“系统浏览器缓存”。')
    profile_dir=Path(profile_dir);profile_dir.mkdir(parents=True,exist_ok=True)
    deadline=time.monotonic()+timeout;found=None;tasks=set();observed_headers={};closed=False
    async with async_playwright() as p:
        try:
            context=await p.chromium.launch_persistent_context(str(profile_dir),channel=channel,headless=headless,locale='zh-CN',viewport={'width':1100,'height':760},timeout=20000)
        except BrowserError as e:
            raise UserError('捕获浏览器未能启动。请关闭此前的捕获窗口后重试，或切换系统浏览器缓存。') from e
        async def response_received(response):
            nonlocal found
            if stop.is_set() or found:return
            u=urlsplit(response.url);host=(u.hostname or '').lower()
            if not (host=='douyin.com' or host.endswith('.douyin.com')) and not test_url:return
            if '/aweme/v1/web/aweme/' not in u.path or not u.path.endswith(('/detail/','/post/')):return
            if response.status!=200:return
            try:
                data=await asyncio.wait_for(response.json(),8)
                media=media_from_response(data,vid)
                if media:found=media
            except (BrowserError,ValueError,asyncio.TimeoutError):pass
        async def request_sent(request):
            u=urlsplit(request.url);host=(u.hostname or '').lower()
            if not host.endswith(('.douyinvod.com','.zjcdn.com','.bytecdn.cn','.bytecdn.com')):return
            try:
                h=await request.all_headers()
                observed_headers[request.url]={k:v for k,v in h.items() if k.lower() in {'referer','origin','user-agent','cookie','authorization'}}
                if len(observed_headers)>100:observed_headers.pop(next(iter(observed_headers)))
            except BrowserError:pass
        def schedule(fn,event):
            task=asyncio.create_task(fn(event));tasks.add(task);task.add_done_callback(tasks.discard)
        context.on('response',lambda r:schedule(response_received,r))
        context.on('request',lambda r:schedule(request_sent,r))
        def on_close():
            nonlocal closed
            closed=True
        context.on('close',on_close)
        page=context.pages[0] if context.pages else await context.new_page()
        emit({'status':'正在实时捕获目标视频；如页面要求登录或验证，请在浏览器中完成。'})
        navigation=asyncio.create_task(page.goto(test_url or 'https://www.douyin.com/video/'+vid,wait_until='domcontentloaded',timeout=30000))
        last_cache=time.monotonic();last_notice=0
        try:
            while not found:
                if stop.is_set():raise Paused('已停止等待')
                if closed:raise Paused('捕获窗口已关闭，已停止等待')
                now=time.monotonic()
                if now>=deadline:raise UserError('实时捕获超时。请确认视频可播放，或切换系统浏览器缓存。')
                if navigation.done():
                    try:navigation.result()
                    except BrowserError:pass
                if not test_url and now-last_cache>=5:
                    last_cache=now
                    try:
                        cached=await asyncio.to_thread(identify,vid,extra,stop,lambda p:None)
                        if cached:found=cached;break
                    except CacheMiss:pass
                if now-last_notice>=10:
                    last_notice=now;emit({'status':'等待目标视频响应…可在捕获窗口播放；程序同时检查本机缓存。'})
                await asyncio.sleep(.15)
            if stop.is_set():raise Paused('已停止等待')
            for variant in found['variants']:
                variant['request_headers']={url:observed_headers[url] for url in variant['urls'] if url in observed_headers}
            # Carry the browser UA for alternative CDN URLs; no session credentials copied.
            try:ua=await asyncio.wait_for(page.evaluate('navigator.userAgent'),2)
            except (BrowserError,asyncio.TimeoutError):ua='Mozilla/5.0'
            for variant in found['variants']:
                for url in variant['urls']:
                    variant['request_headers'].setdefault(url,{'user-agent':ua,'referer':'https://www.douyin.com/'})
            return found
        finally:
            if not navigation.done():navigation.cancel()
            await asyncio.gather(navigation,return_exceptions=True)
            for task in list(tasks):task.cancel()
            await asyncio.gather(*tasks,return_exceptions=True)
            try:await asyncio.wait_for(context.close(),8)
            except (BrowserError,asyncio.TimeoutError):logging.warning('Capture browser cleanup did not complete promptly')

def capture_video(vid,profile_dir,extra,stop,emit,timeout=300,headless=False):
    if stop.is_set():raise Paused('已停止等待')
    return asyncio.run(_capture(str(vid),profile_dir,extra,stop,emit,timeout,headless))
