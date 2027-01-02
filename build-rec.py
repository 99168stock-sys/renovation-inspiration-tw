#!/usr/bin/env python3
# 家電家具推薦專區整合：讀 review-data/rec-*.json 產生卡片併入 index.html
import json, re, glob
from collections import Counter
s=open('index.html',encoding='utf-8').read()
i=s.find('id="data"'); j=s.find('>',i)+1; k=s.find('</script>',j)
items=json.loads(s[j:k])
items=[x for x in items if x.get('c')!='家電家具推薦']
existing_titles={re.sub(r'[（(].*','',x['t']).strip() for x in items}
recs=[]
for f in ['review-data/rec-ac.json','review-data/rec-appliance.json','review-data/rec-furniture.json','review-data/rec-home.json','review-data/rec-south.json']:
    for x in json.load(open(f,encoding='utf-8')):
        x['_file']=f; recs.append(x)
A3={
 '二對二冷氣':'A3規劃客廳+彈性房一組、主臥+次臥一組，室外機前陽台左側疊放；客廳約8坪建議室內機4.1-5.0kW、彈性房約2.4坪2.2-2.8kW、主臥約3.4坪2.8kW、次臥約1.9坪2.2kW，實際以現場熱負荷與管線長度為準，不保證安裝。',
 '冰箱':'A3冰箱位寬≤70、深≤68公分，深度含把手與散熱間隙要再確認。',
 '沙發':'A3沙發預留210×90公分，深度與搬運通道要再量。',
 '床墊':'A3主臥床186×194、次臥110×194公分；台規182×188/105×188較合，IKEA 180×200多半放不進。',
 '床架':'A3主臥186×194、次臥110×194公分，外框尺寸要小於此並留搬運空間。',
 '窗簾與電動窗簾':'A3彈性房L型角窗需L軌與遮光簾，電動軌道先確認電源位置與窗簾盒深度。',
 '電視':'A3電視櫃250×35公分、65吋電視，壁掛或站立先確認深度與走線。',
 '餐桌椅':'A3餐桌140×80公分，椅子拉出與走道要留空間。',
}
def score(x):
    v=x.get('pos',0)*2-x.get('neg',0)
    if x.get('stars'): v+=(x['stars']-4.2)*min(x.get('star_n',0),100)/20
    return round(v,2)
seen=set(); new=[]; dup=0
for idx,x in enumerate(sorted(recs,key=lambda z:-score(z)),1):
    title=f"{x['brand']} {x['model']}".strip()
    key=(x['sub'],re.sub(r'\s','',title).lower())
    if key in seen: dup+=1; continue
    seen.add(key)
    kind=x.get('kind','產品')
    # 與既有店家同名：標店家/品牌仍保留產品卡但註記（同店證據已在店家組）
    warn=x.get('warn','') or ''
    if x['brand'] in existing_titles or any(x['brand'] in t for t in existing_titles):
        warn=(warn+'；既有南部店家組已有同名店卡，本卡為產品/品牌角度。').strip('；')
    rv={'r':x.get('stars'),'n':x.get('star_n',0),'src':x.get('src_name','公開搜尋'),'url':x.get('src',''),
        'read':x.get('pos',0)+x.get('neg',0),'good':[{'t':x['hl'],'n':None}],'bad':[{'t':x['pit'],'n':None}],
        'sum':x.get('fit',''),'warn':warn,'chk':'2027-01-02','type':x['sub'],
        'community':[{'platform':x.get('src_name','公開搜尋'),'rec':x.get('pos',0),'neg':x.get('neg',0),'note':f"推薦證據{x.get('pos',0)}篇、負評/爭議{x.get('neg',0)}篇（本次查證樣本）",'url':x.get('src','')}],
        'pos':x.get('pos',0),'neg':x.get('neg',0),'tier':x.get('tier',''),'spec':x.get('spec',''),'priceTxt':x.get('price','未查到'),
        'kind':kind,'city':x.get('city',''),'a3txt':A3.get(x['sub'],'下單前量A3現場尺寸與安裝條件，不保證安裝。'),'score':score(x)}
    new.append({'id':f"REC{len(new)+1}",'c':'家電家具推薦','sub':x['sub'],'kind':kind,'city':x.get('city',''),
      's':['北歐日式'],'p':'20-30坪','b':'30-60萬','h':'新成屋','col':'淺橡木','m':'系統櫃','sm':'一般','pet':'一般','f':'一般',
      't':title,'d':f"{x.get('tier','')}。{x.get('spec','')} 價格：{x.get('price','未查到')}",
      'u':x.get('src',''),'chk':'2027-01-02','pub':'未查到','pubState':'unchecked','added':'2027-01-02','rv':rv})
items.extend(new)
s=s[:j]+json.dumps(items,ensure_ascii=False,separators=(',',':'))+s[k:]
open('index.html','w',encoding='utf-8').write(s)
print('new',len(new),'dup skipped',dup,'total',len(items))
print(Counter(x['sub'] for x in new)); print(Counter(x['kind'] for x in new)); print(Counter(x['city'] for x in new if x['city']))
for sub in ['二對二冷氣']:
    top=sorted([x for x in new if x['sub']==sub],key=lambda z:-z['rv']['score'])[:5]
    for x in top: print(sub,x['t'],x['rv']['score'],x['rv']['pos'],x['rv']['neg'],x['rv']['r'],x['rv']['n'])
json.dump({'total':len(items),'new':len(new),'subs':dict(Counter(x['sub'] for x in new))},open('/tmp/rec-summary.json','w'))
