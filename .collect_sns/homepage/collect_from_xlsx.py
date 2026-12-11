import sys, json, openpyxl
sys.path.insert(0,'.')
import collect_homepage as ch

wb=openpyxl.load_workbook('/workspace/downloads/tracker_sheet_1211_night.xlsx', data_only=True)
ws=wb['홈페이지']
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
