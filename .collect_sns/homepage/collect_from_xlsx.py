import sys, glob, os, openpyxl
sys.path.insert(0,'.')
import collect_homepage as ch

# 읽기 429 우회 경로: downloads/ 안에서 가장 최근에 받은 tracker_*.xlsx 를 쓴다.
# (매번 파일명을 고치지 않아도 되고, 오래된 export 를 잘못 집는 일을 막는다)
cands = glob.glob('/workspace/downloads/tracker_*.xlsx')
if not cands:
    raise SystemExit('downloads/에 tracker_*.xlsx 가 없습니다. gog sheets export --format xlsx 먼저 실행하세요.')
path = max(cands, key=os.path.getmtime)
print('xlsx:', path, '·', os.path.getmtime(path))
wb = openpyxl.load_workbook(path, data_only=True)
ws = wb['홈페이지']
values=[]
for row in ws.iter_rows(values_only=True):
    vals=[]
    for c in row:
        if c is None: vals.append('')
        elif hasattr(c,'strftime'): vals.append(c.strftime('%Y-%m-%d'))
        else: vals.append(c)
    values.append(list(vals))
# trim trailing empty columns
rows=ch.normalize(values)
print('normalized',len(rows))
ch.save(rows,'구글 시트 · 홈페이지 탭 (xlsx export 경유 · 읽기 429 우회)')
