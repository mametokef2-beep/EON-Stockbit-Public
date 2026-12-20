# EON V7.3.0 | Python standard library | Android / PC | research only
import datetime as dt, json, math, statistics as st, urllib.request, webbrowser, threading
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
WIB=dt.timezone(dt.timedelta(hours=7))
KODE='BMRI BBRI BBNI TLKM ASII INDF UNTR ANTM PGAS KLBF BBCA BBTN BRIS BDMN BNGA BNLI BTPN NISP ARTO MEGA BTPS ADRO AADI PTBA ITMG HRUM INDY MEDC ELSA AKRA BUMI ADMR MBMA MDKA INCO TINS NCKL AMMN BRMS PSAB CTRA BSDE PWON SMRA LPKR DMAS PTPP WIKA WSKT ADHI JSMR CMNP TOWR TBIG MTEL ISAT WIFI EDGE EMTK SCMA MNCN BMTR GOTO BUKA BELI DCII DMMX MLPT ICBP MYOR ULTJ ROTI GOOD CLEO AMRT MIDI MAPI MAPA ERAA RALS LPPF UNVR SIDO KAEF HEAL MIKA SILO SRAJ PRDA TSPC SMGR INTP SMCB JPFA CPIN MAIN LSIP AALI'.split()
import time
def bars(k):
    from urllib.parse import quote
    from urllib.error import HTTPError
    sym=k+'.JK' if k!='^JKSE' else k
    errors=[]
    for host in ('query1','query2'):
        try:
            url='https://'+host+'.finance.yahoo.com/v8/finance/chart/'+quote(sym,safe='')+'?interval=1d&range=5y'
            req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0','Accept':'application/json'})
            with urllib.request.urlopen(req,timeout=20) as f:
                chart=json.load(f)['chart']
            if chart.get('error') or not chart.get('result'):raise ValueError('Yahoo chart kosong/error')
            r=chart['result'][0]
            if r['meta']['symbol']!=sym or r['meta']['currency']!='IDR':raise ValueError('Symbol/currency')
            q=r['indicators']['quote'][0]; now=dt.datetime.now(WIB); out={}
            for t,o,h,l,c,v in zip(r['timestamp'],*(q[x] for x in ['open','high','low','close','volume'])):
                d=dt.datetime.fromtimestamp(t,WIB).date()
                if d>now.date() or (d==now.date() and now.hour<17):continue
                if all(x is not None and math.isfinite(x) for x in (o,h,l,c,v)) and 0<l<=min(o,c)<=max(o,c)<=h and v>=0:out[d]=(d,o,h,l,c,v)
            if len(out)<100:raise ValueError('Data historis kurang dari 100 hari')
            return [out[d] for d in sorted(out)]
        except Exception as e:
            errors.append(host+': '+type(e).__name__+' '+str(e)[:160])
            if isinstance(e,HTTPError) and e.code==429:break
            time.sleep(1)
    raise RuntimeError(sym+' | '+'; '.join(errors))
def ema(a,n):
    z=a[0]; out=[]
    for x in a:z+=(x-z)*2/(n+1);out.append(z)
    return out
def tick(x):return 1 if x<200 else 2 if x<500 else 5 if x<2000 else 10 if x<5000 else 25
def floorprice(x):return math.floor(x/tick(x))*tick(x)
def ceilprice(x):return math.ceil(x/tick(x))*tick(x)
def metrics(rows,market):
    c=[r[4] for r in rows]; h=[r[2] for r in rows]; l=[r[3] for r in rows]; v=[r[5] for r in rows]; p=c[-1]
    sma=lambda n:st.mean(c[-n:]); e9=ema(c,9)[-1];e21=ema(c,21)[-1];mac=[a-b for a,b in zip(ema(c,12),ema(c,26))]; hist=mac[-1]-ema(mac,9)[-1]
    dif=[b-a for a,b in zip(c,c[1:])]; g=ema([max(0,x) for x in dif],27)[-1]; loss=ema([max(0,-x) for x in dif],27)[-1];rsi=100*g/(g+loss) if g+loss else 50
    tr=[max(h[i]-l[i],abs(h[i]-c[i-1]),abs(l[i]-c[i-1])) for i in range(1,len(c))];atr=ema(tr,27)[-1]
    plus=[];minus=[]
    for i in range(1,len(c)):
        u=h[i]-h[i-1];d=l[i-1]-l[i];plus.append(u if u>max(d,0) else 0);minus.append(d if d>max(u,0) else 0)
    dx=[100*abs(a-b)/(a+b) if a+b else 0 for a,b in zip(ema(plus,27),ema(minus,27))];adx=ema(dx,27)[-1]
    med=st.median(v[-21:-1]);rv=v[-1]/med if med else 0;obv=sum(v[i]*(1 if dif[i-1]>0 else -1 if dif[i-1]<0 else 0) for i in range(len(c)-20,len(c)))
    support=min(l[-21:-1]);res=max(h[-21:-1]);sd=st.pstdev(c[-20:]);low=sma(20)-2*sd;high=sma(20)+2*sd;sto=100*(p-min(l[-14:]))/max(max(h[-14:])-min(l[-14:]),1e-9);roc=100*(p/c[-6]-1)
    liq=st.median([a*b for a,b in zip(c[-20:],v[-20:])]);m=market.get(rows[-1][0]);m0=market.get(rows[-21][0]);rs=(p/c[-21]-m/m0)*100 if m and m0 else None
    groups={'Tren':5*sum([p>sma(5),sma(5)>sma(20),sma(20)>sma(50),e9>e21]),'Momentum':5*sum([45<=rsi<=70,hist>0,0<roc<10]),'Volume':5*sum([rv>=1,rv>=1.5,obv>0]),'Struktur':5*sum([p>sma(20),p>=res or p>=res*.98,p<=high]),'Risiko':5*sum([.005<=atr/p<=.04,adx>=20,20<=sto<=90]),'Likuiditas':10 if liq>=1e10 else 0,'Pasar':10 if rs is not None and rs>0 else 0}
    return dict(score=sum(groups.values()),groups=groups,SMA5=sma(5),SMA20=sma(20),SMA50=sma(50),EMA9=e9,EMA21=e21,RSI=rsi,MACD=mac[-1],Histogram=hist,ATR=atr,ADX=adx,RVOL=rv,OBV20=obv,BB_low=low,BB_high=high,Stochastic=sto,ROC5=roc,Support=support,Resistance=res,Liquidity=liq,RS_IHSG=rs)
def plan(p,budget,atr):
    p=floorprice(p); sl=ceilprice(p-max(p*.02,atr));tp=floorprice(p+max(p*.05,2.5*(p-sl)));cost=p*100.15;risk=cost-sl*99.75;gain=tp*99.75-cost
    lot=max(0,min(int(budget/cost),int(budget*.02/risk))) if cost>0 and risk>0 and sl>0 and sl<p else 0
    return dict(price=p,stop=sl,target=tp,lot=lot,cost=cost*lot,loss=risk*lot,gain=gain*lot,rr=gain/risk if risk>0 else 0)
def market_state(market,day):
    md=sorted(d for d in market if d<=day)[-20:]
    if len(md)<20 or md[-1]!=day:return dict(status='DATA TIDAK LENGKAP',close=None,sma20=None)
    close=market[md[-1]]; avg=st.mean(market[d] for d in md)
    return dict(status='BULLISH / NETRAL' if close>=avg else 'BEARISH',close=close,sma20=avg)
def evaluate(rows,market,budget):
    a=metrics(rows[-100:],market);b=plan(rows[-1][4],budget,a['ATR']); reasons=[]
    if a['score']<80:reasons.append('Skor <80')
    if a['RS_IHSG'] is None:reasons.append('IHSG tidak lengkap')
    elif a['RS_IHSG']<=0:reasons.append('Kinerja relatif IHSG lemah')
    state=market_state(market,rows[-1][0])
    if state['status']=='DATA TIDAK LENGKAP':reasons.append('Data IHSG tidak lengkap')
    elif state['status']=='BEARISH':
        if a['score']<85 or a['RS_IHSG'] is None or a['RS_IHSG']<2 or rows[-1][4]<=a['SMA20'] or a['Liquidity']<2e10:
            reasons.append('Filter bearish ketat: skor 85, RS 2 poin, tren positif, likuiditas Rp20 miliar')
    if a['Liquidity']<1e10 or rows[-1][5]<=0:reasons.append('Likuiditas')
    if b['lot']<1 or b['rr']<2:reasons.append('Modal/risiko')
    if not 200<=b['price']:reasons.append('Harga minimum')
    return dict(**a,**b,reasons=reasons)
def simulate(rows,market,budget,start,end,horizon,signals):
    i=start;equity=budget;peak=budget;dd=0;pn=[];eligible=0;unfilled=0
    while i+horizon<end:
        a=signals[i]
        if a['reasons']:i+=1;continue
        eligible+=1
        entry=ceilprice(rows[i+1][1]*1.001)
        b=plan(entry,equity,a['ATR'])
        if entry!=b['price'] or b['lot']<1 or b['rr']<2 or entry>a['price']:
            unfilled+=1;i+=1;continue
        exitp=rows[i+horizon][4];j=i+horizon
        for j0 in range(i+1,i+horizon+1):
            _,o,h,l,c,v=rows[j0]
            if l<=b['stop']:exitp=min(o,b['stop']);j=j0;break
            if h>=b['target']:exitp=b['target'];j=j0;break
        pnl=(floorprice(exitp*.999)*99.75-entry*100.15)*b['lot']
        pn.append(pnl);equity+=pnl;peak=max(peak,equity);dd=max(dd,(peak-equity)/peak);i=j
    return pn,equity,dd,eligible,unfilled

def backtest(rows,market,budget):
    regime=market_state(market,rows[-1][0])['status']
    # Expanding chronological training, four forward test blocks.
    n=len(rows);start=max(100,n//2)
    signals={i:evaluate(rows[i-99:i+1],market,budget) for i in range(100,n)}
    for i,a in signals.items():
        if market_state(market,rows[i][0])['status']!=regime:a['reasons'].append('Rezim berbeda')
    pn=[];equity=budget;peak=budget;dd=0;eligible=0;unfilled=0;chosen=[]
    for fold in range(4):
        lo=start+(n-start)*fold//4;hi=start+(n-start)*(fold+1)//4
        if hi-lo<=5:continue
        trials=[]
        for h in range(1,6):
            p,e,d,_,_=simulate(rows,market,budget,100,lo,h,signals)
            trials.append((sum(p) if len(p)>=10 else float('-inf'),-h,h))
        best=max(trials)
        h=best[2] if math.isfinite(best[0]) else 5
        chosen.append(str(h))
        p,_,_,a,b=simulate(rows,market,equity,lo,hi,h,signals)
        eligible+=a;unfilled+=b
        for x in p:
            pn.append(x);equity+=x;peak=max(peak,equity);dd=max(dd,(peak-equity)/peak)
    pos=sum(x for x in pn if x>0);neg=-sum(x for x in pn if x<0)
    return dict(regime=regime,trades=len(pn),win_rate=100*sum(x>0 for x in pn)/len(pn) if pn else None,net=sum(pn),drawdown=100*dd,profit_factor=pos/neg if neg else None,expectancy=st.mean(pn) if pn else None,period=str(rows[start][0]) if start<n else '-',horizon_per_fold=', '.join(chosen),eligible_signals=eligible,unfilled=unfilled,method='Expanding walk-forward; fixed initial capital signal filter')

def historical_gate(b):
    reasons=[]
    if b['trades']<50:reasons.append('Transaksi historis <50')
    if b['win_rate'] is None or b['win_rate']<50:reasons.append('Win rate <50% / N/A')
    if b['profit_factor'] is None or b['profit_factor']<1.5:reasons.append('Profit factor <1,5 / N/A')
    if b['expectancy'] is None or b['expectancy']<=0:reasons.append('Expectancy tidak positif')
    if b['net']<=0:reasons.append('Laba historis tidak positif')
    if b['drawdown']>10:reasons.append('Drawdown >10%')
    return reasons

def scan(budget,progress=lambda n:None,limit=5):
    codes=KODE[:limit]
    from pathlib import Path
    import os
    checkpoint=Path(__file__).resolve().with_name('EON_scan_checkpoint.json')
    marketrows=bars('^JKSE');day=marketrows[-1][0];market={r[0]:r[4] for r in marketrows}; now=dt.datetime.now(WIB)
    def one(k):
        try:
            r=bars(k)
            if len(r)<100 or r[-1][0]!=day:raise ValueError('Data pendek/tanggal berbeda')
            a=evaluate(r,market,budget);a.update(k=k,valid=True)
            return a
        except Exception as e:return dict(k=k,valid=False,reasons=[str(e)[:120]])
    key={'version':'7.3','day':str(day),'budget':budget,'codes':codes}
    results=[]
    try:
        saved=json.loads(checkpoint.read_text())
        if saved['key']==key and not saved.get('complete'):
            candidate=saved['results']
            if isinstance(candidate,list) and [x['k'] for x in candidate]==codes[:len(candidate)]:
                results=candidate
    except (OSError,ValueError,KeyError,TypeError):pass
    def save(complete=False):
        tmp=checkpoint.with_suffix('.tmp')
        tmp.write_text(json.dumps({'key':key,'results':results,'complete':complete},allow_nan=False))
        os.replace(tmp,checkpoint)
    progress(len(results))
    for offset in range(len(results),len(codes),10):
        for k in codes[offset:offset+10]:
            results.append(one(k))
            save()
            progress(len(results))
        time.sleep(.25)
    candidates=sorted([a for a in results if a['valid']],key=lambda a:a['score'],reverse=True)[:5]
    for a in results:
        if a['valid'] and not a['reasons'] and a not in candidates:
            a['reasons'].append('Belum lolos seleksi lima kandidat untuk backtest')
    for i,a in enumerate(candidates):
        progress(len(codes)+i)
        if 'backtest' in a:
            progress(len(codes)+i+1)
            continue
        a['reasons']=[x for x in a['reasons'] if not x.startswith('Backtest gagal: ')]
        try:
            rows=bars(a['k'])
            if len(rows)<100 or rows[-1][0]!=day:raise ValueError('Data berubah saat backtest')
            a['backtest']=backtest(rows,market,budget)
            a['reasons'].extend(historical_gate(a['backtest']))
        except Exception as e:a['reasons'].append('Backtest gagal: '+str(e)[:120])
        save()
        progress(len(codes)+i+1)
        time.sleep(.5)
    save(True)
    valid=sum(r['valid'] for r in results);blocked=valid<len(codes)*.8 or (now.date()-day).days>4
    picks=sorted([r for r in results if r['valid'] and not r['reasons'] and 'backtest' in r],key=lambda r:(r['backtest']['expectancy'],r['score']),reverse=True)
    return dict(day=str(day),attempted=len(candidates),validated=sum('backtest' in a for a in results),valid=valid,total=len(codes),blocked=blocked,market=market_state(market,day),picks=[],research=[] if blocked else picks[:5],watch=sorted([r for r in results if r['valid'] and r['reasons']],key=lambda r:r['score'],reverse=True)[:5],results=results)
PAGE='''<!doctype html><html lang="id"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>EON V7.3</title><style> *{box-sizing:border-box}body{background:#101c2d;color:#e8f2ff;font:16px system-ui;margin:18px}main{max-width:800px;margin:auto}article,section{background:#1b3047;padding:16px;border-radius:14px;margin:14px 0}input,button{width:100%;padding:14px;border:0;border-radius:8px;font:inherit;margin:8px 0}button{background:#64e3b4;font-weight:bold}a{color:#64e3b4}small{color:#c2d1e1}pre{white-space:pre-wrap}table{width:100%;border-collapse:collapse}td{padding:7px;border-bottom:1px solid #40546b} </style><main><h1>EON SMART TRADING V7.3</h1><p>Market Adaptive | Simpan progres setiap saham</p><section>Modal (Rp)<input id="budget" type="number" value="500000"><details><summary>Diagnostik (jika ada gangguan)</summary><button id="ping">1. TES SERVER</button><button id="data">2. TES DATA TLKM</button><button id="bt">3. TES BACKTEST TLKM</button></details><label for="limit">Cakupan pemindaian</label><select id="limit" style="width:100%;padding:12px;font:inherit"><option value="5">5 saham</option><option value="10">10 saham</option><option value="20">20 saham</option><option value="50">50 saham</option><option value="98" selected>98 saham</option></select><button id="go">CARIKAN SAHAM TERBAIK</button><small>Yahoo Finance, bukan real-time. Tidak mengirim order. Bukan penasihat keuangan.</small></section><div id="out"></div><details><summary>Metode dan batasan</summary><p>Filter historis: minimal 50 transaksi, win rate 50%, profit factor 1,5, expectancy dan laba positif, drawdown maksimal 10%. Ambang eksperimen, belum tervalidasi independen. Filter bearish lebih ketat; backtest menggunakan rezim pasar yang sama dengan kondisi terakhir. Semua kandidat hanya simulasi. Walk-forward empat blok pada separuh akhir data per saham, bukan portofolio. Horizon dipilih dari data sebelumnya; default 5 hari jika sampel training kurang. Drawdown berdasarkan transaksi tertutup. Data historis dapat terpengaruh aksi korporasi dan survivorship bias. Stop limit dapat gagal terjual. Periksa berita, suspensi, spread dan harga Stockbit secara manual.</p></details></main><script>const $=x=>document.getElementById(x),rp=x=>'Rp'+Math.round(x).toLocaleString('id-ID');function node(tag,s,parent){let e=document.createElement(tag);e.textContent=s;parent.append(e);return e}function table(obj,parent){let t=node('table','',parent);for(let [k,v] of Object.entries(obj)){let r=node('tr','',t);node('td',k,r);node('td',v===null?'N/A':typeof v==='number'?v.toLocaleString('id-ID',{maximumFractionDigits:2}):String(v),r)}}async function diagnostic(mode){let out=$('out');for(let id of ['ping','data','bt','go'])$(id).disabled=true;try{out.textContent='Tes '+mode+'...';let r=await fetch(mode==='ping'?'/ping':'/start?budget='+Number($('budget').value)+'&mode='+mode,{cache:'no-store'});let d=await r.json();if(!r.ok)throw Error(d.error||'HTTP '+r.status);while(d.state==='running'){out.textContent='Tes '+mode+' berjalan | '+d.done+'/'+d.total;await new Promise(resolve=>setTimeout(resolve,1500));r=await fetch('/status',{cache:'no-store'});d=await r.json();if(!r.ok)throw Error(d.error||'HTTP '+r.status)}if(d.state==='error')throw Error(d.error);if(mode!=='ping'&&d.state!=='done')throw Error('Server restart');out.textContent='TES BERHASIL: '+mode;node('pre',JSON.stringify(d.result||d,null,2),out)}catch(e){out.textContent='TES GAGAL ('+mode+'): '+e.message}finally{for(let id of ['ping','data','bt','go'])$(id).disabled=false}}$('ping').onclick=()=>diagnostic('ping');$('data').onclick=()=>diagnostic('data');$('bt').onclick=()=>diagnostic('backtest');$('go').onclick=async()=>{let b=Number($('budget').value);if(!Number.isSafeInteger(b)||b<=0)return alert('Modal tidak valid');$('go').disabled=true;let out=$('out');out.textContent='Mencari kandidat saham. Tunggu beberapa menit…';try{let r=await fetch('/start?budget='+b+'&limit='+$('limit').value,{cache:'no-store'});let d=await r.json();if(!r.ok)throw Error(d.error||'HTTP '+r.status);let failures=0;while(d.state==='running'){out.textContent=d.done<d.limit?'Memindai saham: '+d.done+'/'+d.limit:'Validasi historis: '+(d.done-d.limit)+'/5 | '+Math.floor(100*d.done/(d.limit+5))+'%';await new Promise(resolve=>setTimeout(resolve,2000));try{r=await fetch('/status',{cache:'no-store'});d=await r.json();if(!r.ok)throw Error(d.error||'HTTP '+r.status);failures=0}catch(e){if(++failures>=30)throw Error('Server Python tidak merespons. Buka kembali program dari editor Pydroid.');out.textContent='Koneksi terputus, mencoba lagi ('+failures+'/30)';}}if(d.state==='error')throw Error(d.error);if(d.state!=='done')throw Error('Server dimulai ulang; silakan analisis kembali');d=d.result;out.textContent='';node('h2',d.day+' | '+d.valid+'/'+d.total+' data valid',out);let decision=node('section','',out);node('h2',d.blocked?'DATA BELUM MEMADAI':d.research.length?'KANDIDAT SIMULASI — BELUM SINYAL BELI':'TUNGGU — BELUM ADA KANDIDAT',decision);node('p',d.blocked?'Data kurang atau usang.':d.research.length?'Lolos filter eksperimen; hanya simulasi sampai data dan strategi diverifikasi.':d.market.status==='BEARISH'?'Pasar turun; belum ada kandidat yang lolos filter adaptif dan validasi historis.':'Belum ada saham yang memenuhi semua syarat strategi.',decision);node('p','Validasi historis selesai: '+d.validated+'/'+d.attempted+' saham terpilih. Data harga belum diverifikasi independen.',decision);let market=node('details','',out);node('summary','Detail kondisi IHSG',market);table(d.market,market);for(let a of d.research){let c=node('article','',out);node('h2',a.k+' — '+a.score+'/100',c);table({'Batas harga beli acuan':rp(a.price),'Jumlah lot simulasi':a.lot,'Dana termasuk estimasi biaya':rp(a.cost),'Target jual':rp(a.target),'Pemicu stop loss':rp(a.stop),'Estimasi laba bersih':rp(a.gain),'Estimasi rugi jika stop terisi':rp(a.loss),'Reward/risk':a.rr},c);let det=node('details','',c);node('summary','Indikator & skor',det);table(a.groups,det);table(Object.fromEntries(Object.entries(a).filter(([k,v])=>typeof v==='number'&&!['price','lot','cost','target','stop','gain','loss','rr','score'].includes(k))),det);let hist=node('details','',c);node('summary','Hasil validasi historis',hist);table(a.backtest,hist);node('p','Cek harga aktual, spread, antrean bid, suspensi dan biaya. Stop loss tidak menjamin saham terjual. Horizon uji 1–5 hari, bukan janji keuntungan.',c);let link=node('a','Buka halaman saham Stockbit',c);link.href='https://stockbit.com/symbol/'+a.k;link.target='_blank';link.rel='noopener'}let watch=node('section','',out);node('h3','Pantauan saja — bukan sinyal beli',watch);for(let a of d.watch){let w=node('details','',watch);node('summary',a.k+' — '+a.score+'/100',w);node('p',a.reasons.join('; '),w);table(a.groups,w);if(a.backtest)table(a.backtest,w);else node('p','Backtest belum tersedia: di luar lima skor terbaik atau terjadi gangguan.',w)}let det=node('details','',out);node('summary','Semua hasil pemindaian',det);for(let a of d.results){let item=node('details','',det);node('summary',a.k+' — '+(a.valid?a.score+'/100 ':'')+(a.reasons.join('; ')||'Lolos filter'),item);if(a.valid){table(a.groups,item);table({RS_IHSG:a.RS_IHSG,Liquidity:a.Liquidity,ATR:a.ATR},item)}if(a.backtest)table(a.backtest,item)}}catch(e){out.textContent='Analisis gagal: '+e.message+' | Pastikan server Pydroid masih aktif.'}finally{$('go').disabled=false}};</script></html>'''
JOB_LOCK=threading.Lock()
JOB={'state':'idle'}
def run_job(b,mode='all',limit=5):
    def progress(n):
        with JOB_LOCK:JOB['done']=n
    try:
        if mode=='all':result=scan(b,progress,limit)
        else:
            m=bars('^JKSE'); rows=bars('TLKM');progress(1)
            result={'ticker':'TLKM','bars':len(rows),'last_date':str(rows[-1][0]),'last_close':rows[-1][4],'IHSG_bars':len(m)}
            if mode=='backtest':result['backtest']=backtest(rows,{x[0]:x[4] for x in m},b)
        with JOB_LOCK:JOB.update(state='done',result=result)
    except Exception as e:
        print('Scan error:',repr(e),flush=True)
        with JOB_LOCK:JOB.update(state='error',error=type(e).__name__+': '+str(e)[:400])
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        u=urlparse(self.path)
        try:
            if u.path=='/':data=PAGE.encode();typ='text/html; charset=utf-8'
            elif u.path=='/ping':
                data=json.dumps({'status':'OK','version':'V7.3'}).encode();typ='application/json'
            elif u.path=='/start':
                b=int(parse_qs(u.query)['budget'][0]);mode=parse_qs(u.query).get('mode',['all'])[0]
                limit=int(parse_qs(u.query).get('limit',['5'])[0])
                if limit not in (5,10,20,50,len(KODE)):raise ValueError('Jumlah saham tidak valid')
                if mode not in ('all','data','backtest'):raise ValueError('Mode invalid')
                if not 0<b<=10**12:raise ValueError('Modal tidak valid')
                with JOB_LOCK:
                    if JOB['state']=='running' and (JOB['budget']!=b or JOB.get('mode')!=mode or JOB.get('limit')!=limit):raise ValueError('Analisis modal lain masih berjalan')
                    if JOB['state']!='running':
                        JOB.clear();JOB.update(state='running',done=0,total=limit if mode=='all' else 1,budget=b,mode=mode,limit=limit)
                        threading.Thread(target=run_job,args=(b,mode,limit),daemon=True).start()
                    data=json.dumps(JOB,allow_nan=False).encode()
                typ='application/json'
            elif u.path=='/status':
                with JOB_LOCK:data=json.dumps(JOB,allow_nan=False).encode()
                typ='application/json'
            else:self.send_error(404);return
        except Exception as e:
            print('Scan error:',repr(e),flush=True)
            data=json.dumps({'error':type(e).__name__+': '+str(e)[:400]}).encode()
            self.send_response(503);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data);return
        self.send_response(200);self.send_header('Cache-Control','no-store');self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
# Public distribution: no credentials. Trust the fixed HTTPS repository.
def startup_update():
    import os, sys, base64, hashlib
    from pathlib import Path
    if os.environ.get('EON_UPDATE_RUNNING')=='1':return
    target=Path(__file__).resolve()
    try:
        url='https://api.github.com/repos/mametokef2-beep/EON-Stockbit-Public/contents/EON_Smart_Trading_V2.py'
        req=urllib.request.Request(url,headers={'Accept':'application/vnd.github+json','User-Agent':'EON-HP'})
        with urllib.request.urlopen(req,timeout=8) as f:data=json.load(f)
        if data.get('type')!='file' or data.get('encoding')!='base64':raise ValueError('Format')
        new=base64.b64decode(data['content'])
        if hashlib.sha1(('blob '+str(len(new))+'\0').encode()+new).hexdigest()!=data['sha']:raise ValueError('Integrity')
        if new==target.read_bytes():return
        if not new.startswith(b'# EON V'):raise ValueError('Invalid program')
        compile(new,str(target),'exec')
        backup=target.with_suffix('.bak');temp=target.with_suffix('.tmp')
        backup.write_bytes(target.read_bytes());temp.write_bytes(new);temp.replace(target)
        print('Update berhasil. Menjalankan versi terbaru...',flush=True)
        os.environ['EON_UPDATE_RUNNING']='1'
        try:os.execv(sys.executable,[sys.executable,str(target)])
        except OSError:
            print('Buka ulang program untuk versi terbaru.',flush=True)
    except Exception as e:
        print('Update dilewati:',type(e).__name__,flush=True)

if __name__=='__main__':
    startup_update()
    server=ThreadingHTTPServer(('127.0.0.1',8765),Handler);print('EON V7.3 aktif: http://127.0.0.1:8765',flush=True)
    try:webbrowser.open('http://127.0.0.1:8765')
    except Exception:pass
    server.serve_forever()