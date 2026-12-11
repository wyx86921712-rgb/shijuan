#!/usr/bin/env python3
"""把青灯主页面（Claude 版 index.html）做成独立版：python3 tools/build.py 主页面index.html 输出文件夹
   输出文件夹里需已有 vendor/（第三方组件）与图标；本脚本改写 index.html，并重写 sw.js、manifest、读我.txt。"""
import sys,os,re,json,time
src,out=sys.argv[1],sys.argv[2]
s=open(src,encoding='utf-8').read()
def rep(a,b,count=1):
    global s
    n=s.count(a)
    if n<1: raise SystemExit('构建失败，找不到：'+a[:80])
    s=s.replace(a,b) if count==0 else s.replace(a,b,count)
# 1. 去掉 Claude 专用标签与外部字体
s=re.sub(r'<script type="application/json" id="claude-artifacts-manifest">.*?</script>\n','',s,count=1)
s=re.sub(r'<meta name="claude:search"[^>]*>\n','',s,count=1)
s=re.sub(r'<link rel="preconnect" href="https://fonts.googleapis.com">\n','',s,count=1)
s=re.sub(r'<link href="https://fonts.googleapis.com/[^"]*" rel="stylesheet">\n','<link href="vendor/fonts/noto-serif-sc/400.css" rel="stylesheet" media="print" onload="this.media=\'all\'">\n<link href="vendor/fonts/noto-serif-sc/600.css" rel="stylesheet" media="print" onload="this.media=\'all\'">\n',s,count=1)
s=re.sub(r'<link href="https://cdn.jsdelivr.net/npm/lxgw-wenkai-screen-webfont[^"]*" rel="stylesheet">\n','',s,count=1)
# 2. 独立版标记、主屏幕 App 所需的标签
rep('<title>青灯</title>','<title>青灯</title>\n<script>window.SHIJUAN_STANDALONE=1</script>\n<style>#bInstall,#bLib{display:none!important}</style>\n<link rel="manifest" href="manifest.webmanifest">\n<link rel="icon" href="icon-192.png">\n<link rel="apple-touch-icon" href="icon-512.png">\n<meta name="theme-color" content="#f6f4ef">\n<meta name="apple-mobile-web-app-capable" content="yes">\n<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">\n<meta name="mobile-web-app-capable" content="yes">\n<meta name="apple-mobile-web-app-title" content="青灯">')
# 3. 没有网络字体时，优先用系统里可能有的思源宋体
rep('"Noto Serif SC","Songti SC"','"Noto Serif SC","Noto Serif CJK SC","Source Han Serif SC","Songti SC"',0)
# 4. 版本号、组件改为本地
s=re.sub(r"const BUILD='[^']*'","const BUILD='"+time.strftime('%m-%d %H:%M')+"'",s,count=1)
rep("const CDN='https://cdnjs.cloudflare.com/ajax/libs/';","const CDN='vendor/';")
# 5. 独立版的说明文字
rep("'同步：在手机和电脑上都打开青灯，读到哪一页、夹了哪些书签会自动跟过去。书的文件本身不上传，所以两边各收一次同一个文件即可。","'数据：书、进度、划线都只存在这台设备里。书架底部的「备份全部」能把它们打成一个 zip，换设备时用「从备份恢复」带过去。")
rep("const T={local:'仅存本机',","const T={local:'本机',")
rep(":'书只存在这台设备里；进度、书签随你的账号在手机与电脑间同步，在另一台设备收入同一个文件即可接着读。'}",":'书、进度与笔记只存在这台设备里，不联网，也不经过任何账号。换设备时，用上面的「备份全部」与「从备份恢复」搬运（可以把备份存进 iCloud 云盘）。'}")
rep("恢复：在青灯（Claude 版或离线版）里点「从备份恢复」","恢复：在青灯里点「从备份恢复」")
# 6. 离线缓存（只在 http/https 下注册）
i=s.rindex("</body>");s=s[:i]+"<script>if('serviceWorker' in navigator&&/^https?:$/.test(location.protocol)&&!/claude/.test(location.host))navigator.serviceWorker.register('sw.js').catch(()=>{})</script>\n"+s[i:]
open(os.path.join(out,'index.html'),'w',encoding='utf-8').write(s)
vend=['vendor/jszip/3.10.1/jszip.min.js','vendor/pdf.js/3.11.174/pdf.min.js','vendor/pdf.js/3.11.174/pdf.worker.min.js','vendor/mammoth/1.8.0/mammoth.browser.min.js','vendor/anthropic/sdk.bundle.mjs']
for v in vend: assert os.path.exists(os.path.join(out,v)),v
files=['./','./index.html','./manifest.webmanifest','./icon-192.png','./icon-512.png']+['./'+v for v in vend]
open(os.path.join(out,'sw.js'),'w',encoding='utf-8').write(f"""// 青灯离线版：把页面与组件缓存在本机，断网也能打开
const C='shijuan-offline-{time.strftime('%Y%m%d%H%M')}';
const FILES={json.dumps(files,ensure_ascii=False)};
self.addEventListener('install',e=>{{e.waitUntil(caches.open(C).then(c=>c.addAll(FILES)).then(()=>self.skipWaiting()))}});
self.addEventListener('activate',e=>{{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==C).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))}});
self.addEventListener('fetch',e=>{{if(e.request.method!=='GET')return;
 if(e.request.mode==='navigate'){{e.respondWith(fetch(e.request.url,{{cache:'no-cache'}}).then(res=>{{if(res.ok){{const cp=res.clone();caches.open(C).then(c=>c.put('./index.html',cp))}}return res}}).catch(()=>caches.match('./index.html')));return}}
 e.respondWith(caches.match(e.request,{{ignoreSearch:true}}).then(r=>r||fetch(e.request).then(res=>{{if(res.ok&&new URL(e.request.url).origin===location.origin){{const cp=res.clone();caches.open(C).then(c=>c.put(e.request,cp))}}return res}})))}});
""")
print('built',len(s))
