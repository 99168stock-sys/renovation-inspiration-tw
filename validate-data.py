#!/usr/bin/env python3
# 裝潢靈感家資料檢查（validate-data）
# 用法：python3 validate-data.py [index.html 路徑]
# 擋（結束碼 1）：ID 重複/空值、必要欄位缺失、JSON 錯誤、筆數比基準少超過 10%、
#               警告類問題比基準線更糟（重複連結組數/發布日期缺失/特價無到期日/A3罐頭話/收錄日缺失）
# 警告（不擋）：上述問題在基準線以內、查核日期全同一天
# 基準線更新規則：問題真的修好後，把 BASELINE 數字改小並在 README 記錄；不可為了過關把基準改大。
import re, json, sys, collections, os

BASELINE = {
    'items': 1101,          # 總筆數基準（少超過 10% 擋）
    'dup_url_groups': 12,  # 重複連結組數（同來源拆多卡，見 README 分型清單）
    'pub_missing': 914,  # 店家卡無發布日（2027-01-02擴充93家誠實標尚未查核，基準隨店家批次調整）    # 發布日期未查到
    'deal_no_exp': 100,    # 特價無到期日（以抓價日+2天為展示上限）
    'a3_canned': 0,        # A3 罐頭套句（2027-01-01 已撤 152 筆，基準歸零）
    'added_missing': 747,  # 本站收錄日未記錄（新資料必填 added，缺失不可再增加）
    'hl_pending': 78,      # 重點待擷錄（亮點只是重複標題的卡，補擷錄後改小）
    'fake_highlight': 0,   # 未標待擷錄卻用標題充亮點（擋）
}
CANNED = {'以山Ai對照：沙發210×90燕麥貓抓布、冰箱寬≤70深≤68、零格柵刷白橡木',
          '以山Ai北歐日式零格柵對照：先量尺寸再下單，避開網紅跟風與過時造型。'}
REQUIRED = ['id', 'c', 's', 't', 'd', 'u', 'chk', 'pub']

def _clean(x):
    x = re.sub(r'（頻道：[^）]*）', '', x or '')
    for pat in [r'完整內容看原片。?', r'重點看原片完整說明，裝修前對照尺寸/材質/預算再決定。?',
                r'重點看原片完整說明，?', r'裝修前對照尺寸/材質/預算再決定。?']:
        x = re.sub(pat, '', x)
    x = re.sub(r'^[^：]{1,14}擷錄：', '', x.strip())
    return x.strip(' 。')
def fake_highlight(x):
    # 亮點只是重複標題（去模板後與標題核心相同/包含/高度重疊）
    c = _clean(x.get('d', ''))
    k = re.sub(r'【[^】]+】|（影片）|（[^）]*Gabo）', '', x.get('t', '')).strip(' 。')
    if not c: return True
    if c == k or c in k: return True
    if k in c and len(c) - len(k) < 12: return True
    if len(c) <= 45 and sum(1 for ch in set(c) if ch in k) / max(1, len(set(c))) > 0.85: return True
    return False

def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'index.html')
    s = open(path, encoding='utf-8').read()
    m = re.search(r'<script[^>]*id="data"[^>]*>(.*?)</script>', s, re.S)
    if not m:
        print('擋：找不到 id="data" 資料區塊'); return 1
    try:
        data = json.loads(m.group(1))
    except Exception as e:
        print('擋：資料 JSON 解析失敗', e); return 1
    def cats(x): return x['c'] if isinstance(x.get('c'), list) else [x.get('c')]
    fails, warns = [], []
    ids = [x.get('id') for x in data]
    dup_id = [i for i, n in collections.Counter(ids).items() if n > 1]
    if dup_id: fails.append(f'ID 重複 {dup_id}')
    if any(not i for i in ids): fails.append('ID 空值')
    missing = [(x.get('id'), k) for x in data for k in REQUIRED if not x.get(k)]
    if missing: fails.append(f'必要欄位缺失 {missing[:10]}（共 {len(missing)}）')
    if len(data) < BASELINE['items'] * 0.9:
        fails.append(f"筆數 {len(data)} 比基準 {BASELINE['items']} 少超過 10%（疑似抓取失敗，保留昨天版本）")
    urls = collections.Counter(x.get('u') for x in data if x.get('u') and x.get('c')!='家電家具推薦')  # 推薦專區同一討論串可推薦多款，同連結多卡屬正常
    stats = {
        'items': len(data),
        'dup_url_groups': sum(1 for n in urls.values() if n > 1),
        'pub_missing': sum(1 for x in data if not re.match(r'\d{4}-\d{2}-\d{2}$', str(x.get('pub', '')))),
        'deal_no_exp': sum(1 for x in data if '特價電器家具' in cats(x) and not x.get('exp')),
        'a3_canned': sum(1 for x in data if x.get('a3') in CANNED),
        'added_missing': sum(1 for x in data if not x.get('added')),
        'hl_pending': sum(1 for x in data if x.get('hlState') == '待擷錄'),
        'fake_highlight': sum(1 for x in data if x.get('hlState') != '待擷錄' and fake_highlight(x)),
    }
    for k in ['dup_url_groups', 'pub_missing', 'deal_no_exp', 'a3_canned', 'added_missing', 'hl_pending', 'fake_highlight']:
        if stats[k] > BASELINE[k]:
            fails.append(f'{k}={stats[k]} 比基準線 {BASELINE[k]} 更糟')
        elif stats[k] > 0:
            warns.append(f'{k}={stats[k]}（基準線 {BASELINE[k]}，警告不擋）')
    chk = collections.Counter(x.get('chk') for x in data)
    if len(chk) == 1:
        warns.append(f'查核日期全同一天 {list(chk)[0]}（{len(data)} 筆，欄位資訊量低，警告）')
    print('資料檢查報告：', json.dumps(stats, ensure_ascii=False))
    for w in warns: print('警告：', w)
    for f in fails: print('擋：', f)
    print('結果：', '不通過，禁止發布' if fails else '通過（警告可發布，但不可比基準更糟）')
    return 1 if fails else 0

if __name__ == '__main__':
    sys.exit(main())
