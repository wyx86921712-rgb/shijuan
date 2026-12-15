// 青灯转发服务（Cloudflare Worker）
// 网页版青灯不能直接读小说网站，由这里代取。只认带对口令的请求，别人拿到地址也用不了。
// 口令放在 Worker 的设置里：变量名 TOKEN，类型选「密钥」（Secret）。
export default {
  async fetch(req, env) {
    const cors = {
      'Access-Control-Allow-Origin': '*',
      'Access-Control-Allow-Headers': '*',
      'Access-Control-Allow-Methods': 'POST, OPTIONS',
      'Access-Control-Expose-Headers': 'X-Final-Url, X-Status, Content-Type',
    };
    const say = (t, status = 200) => new Response(t, { status, headers: { ...cors, 'Content-Type': 'text/plain; charset=utf-8' } });
    if (req.method === 'OPTIONS') return new Response(null, { headers: cors });
    if (req.method !== 'POST') return say('青灯转发服务在运行');
    if (!env.TOKEN) return say('还没设口令：在 Worker 的设置里加一个名为 TOKEN 的密钥', 500);
    if (req.headers.get('X-Token') !== env.TOKEN) return say('口令不对', 403);
    let o;
    try { o = await req.json(); } catch (e) { return say('请求格式不对', 400); }
    let u;
    try { u = new URL(o.url); } catch (e) { return say('网址不对', 400); }
    if (u.protocol !== 'http:' && u.protocol !== 'https:') return say('只转发 http(s) 网址', 400);
    const h = new Headers();
    for (const [k, v] of Object.entries(o.headers || {})) {
      if (!/^(host|content-length|x-token|cf-.*)$/i.test(k)) h.set(k, String(v));
    }
    if (!h.has('User-Agent')) h.set('User-Agent', 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1');
    const body = o.body ? Uint8Array.from(atob(o.body), c => c.charCodeAt(0)) : undefined;
    let r;
    try {
      r = await fetch(u.toString(), { method: o.method || 'GET', headers: h, body, redirect: 'follow' });
    } catch (e) {
      return say('取不到：' + e.message, 502);
    }
    const out = new Headers(cors);
    out.set('X-Final-Url', r.url || u.toString());
    out.set('X-Status', String(r.status));
    out.set('Content-Type', r.headers.get('Content-Type') || 'application/octet-stream');
    return new Response(r.body, { status: 200, headers: out });
  },
};
