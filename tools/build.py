#!/usr/bin/env python3
"""把青灯主页面（Claude 版 index.html）做成独立版：python3 tools/build.py 主页面index.html 输出文件夹
   输出文件夹里需已有 vendor/（第三方组件）与图标；本脚本改写 index.html，并重写 sw.js、manifest、读我.txt。"""
import hashlib,sys,os,re,json,time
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
STAMP=time.strftime('%m-%d %H:%M:%S');s,nb=re.subn(r"const BUILD='[^']*'","const BUILD='"+STAMP+"'",s,count=1);assert nb==1
rep("const CDN='https://cdnjs.cloudflare.com/ajax/libs/';","const CDN='vendor/';")
# 5. 独立版的说明文字
rep("'同步：在手机和电脑上都打开青灯，读到哪一页、夹了哪些书签会自动跟过去。书的文件本身不上传，所以两边各收一次同一个文件即可。","'数据：书、进度、划线都只存在这台设备里。书架底部的「备份全部」能把它们打成一个 zip，换设备时用「从备份恢复」带过去。")
rep("const T={local:'仅存本机',","const T={local:'本机',")
rep(":'书只存在这台设备里；进度、书签随你的账号在手机与电脑间同步，在另一台设备收入同一个文件即可接着读。'}",":'书、进度与笔记只存在这台设备里，不联网，也不经过任何账号。换设备时，用上面的「备份全部」与「从备份恢复」搬运（可以把备份存进 iCloud 云盘）。'}")
rep("恢复：在青灯（Claude 版或离线版）里点「从备份恢复」","恢复：在青灯里点「从备份恢复」")
# 6. 离线缓存（只在 http/https 下注册）。打开时先用本机那份，新版本在后台取
REG="""<script>(()=>{if(!('serviceWorker' in navigator)||!/^https?:$/.test(location.protocol)||/claude/.test(location.host))return;
const sw=navigator.serviceWorker;let had=!!sw.controller;
sw.addEventListener('controllerchange',()=>{if(had)dispatchEvent(new Event('shijuan-update'));had=true});
sw.register('sw.js',{updateViaCache:'none'}).then(r=>{addEventListener('visibilitychange',()=>{if(document.visibilityState==='visible')r.update().catch(()=>{})});
 setTimeout(()=>{sw.ready.then(x=>x.active&&x.active.postMessage('warm')).catch(()=>{})},8000)}).catch(()=>{})})()</script>
"""
i=s.rindex("</body>");s=s[:i]+REG+s[i:]
open(os.path.join(out,'index.html'),'w',encoding='utf-8').write(s)
vend=['vendor/jszip/3.10.1/jszip.min.js','vendor/pdf.js/3.11.174/pdf.min.js','vendor/pdf.js/3.11.174/pdf.worker.min.js','vendor/mammoth/1.8.0/mammoth.browser.min.js','vendor/anthropic/sdk.bundle.mjs']
for v in vend: assert os.path.exists(os.path.join(out,v)),v
core=['./index.html','./manifest.webmanifest','./icon-192.png','./icon-512.png']
# 闲时慢慢补齐：字体、解压、中文 PDF 字符表（识别扫描件的 17MB 不预存，用过一次才留下）
warm=['vendor/fonts/noto-serif-sc/400.css','vendor/fonts/noto-serif-sc/600.css','vendor/pdfjs-data/cmaps-zh.json','vendor/7z-wasm/7zz.umd.js','vendor/7z-wasm/7zz.wasm']
fd='vendor/fonts/noto-serif-sc/files';warm+=[fd+'/'+f for f in sorted(os.listdir(os.path.join(out,fd))) if f.endswith('.woff2')]
for v in warm: assert os.path.exists(os.path.join(out,v)),v
# 组件内容没变，缓存名就不变，更新页面时不必重新下载
h=hashlib.sha1()
for root,ds,fs in os.walk(os.path.join(out,'vendor')):
    ds.sort()
    for f in sorted(fs):
        if f.startswith('.'): continue
        q=os.path.join(root,f);h.update(os.path.relpath(q,out).encode());h.update(open(q,'rb').read())
SW=r"""// 青灯离线版：页面与组件存在本机，打开时不等网络
const C='shijuan-offline-@VER@',V='shijuan-vendor-@VH@',STAMP='@STAMP@';
const CORE=@CORE@,VEND=@VEND@,WARM=@WARM@;
const get=u=>fetch(new Request(u,{cache:'reload'})).then(r=>{if(!r.ok)throw new Error(u+' '+r.status);return r});
self.addEventListener('install',e=>{e.waitUntil((async()=>{const c=await caches.open(C),v=await caches.open(V);
 await Promise.all(CORE.map(async u=>{const r=await get(u);if(u==='./index.html'&&!(await r.clone().text()).includes("const BUILD='"+STAMP+"'"))throw new Error('页面与缓存脚本版本不一致，下次再试');await c.put(u,r)}));
 await Promise.all(VEND.map(async u=>{if(!await v.match(u))await v.put(u,await get(u))}));
 await self.skipWaiting()})())});
self.addEventListener('activate',e=>{e.waitUntil((async()=>{for(const k of await caches.keys())if(k.startsWith('shijuan-')&&k!==C&&k!==V)await caches.delete(k);await self.clients.claim()})())});
let warming=false;
self.addEventListener('message',e=>{if(e.data!=='warm'||warming)return;warming=true;
 e.waitUntil((async()=>{const v=await caches.open(V);for(const u of WARM){if(await v.match(u))continue;await v.put(u,await get(u))}})().catch(()=>{}).then(()=>{warming=false}))});
const ROOT=new URL('./',self.location).pathname;
self.addEventListener('fetch',e=>{const q=e.request,u=new URL(q.url);if(q.method!=='GET'||u.origin!==self.location.origin||!u.pathname.startsWith(ROOT))return;
 const p=u.pathname.slice(ROOT.length);
 if(q.mode==='navigate'){if(p===''||p==='index.html')e.respondWith(caches.open(C).then(c=>c.match('./index.html')).then(r=>r||fetch(q)));return}
 if(p.startsWith('vendor/')){e.respondWith((async()=>{const v=await caches.open(V),hit=await v.match(q,{ignoreSearch:true});if(hit)return hit;const r=await fetch(q);if(r.status===200){const cp=r.clone();e.waitUntil(v.put(q,cp).catch(()=>{}))}return r})());return}
 if(CORE.includes('./'+p))e.respondWith(caches.open(C).then(c=>c.match('./'+p)).then(r=>r||fetch(q)))});
"""
J=lambda x:json.dumps(x,ensure_ascii=False)
for k,v in {'@VER@':time.strftime('%Y%m%d%H%M%S'),'@VH@':h.hexdigest()[:10],'@STAMP@':STAMP,'@CORE@':J(core),'@VEND@':J(['./'+x for x in vend]),'@WARM@':J(['./'+x for x in warm])}.items(): SW=SW.replace(k,v)
open(os.path.join(out,'sw.js'),'w',encoding='utf-8').write(SW)
print('built',len(s))
