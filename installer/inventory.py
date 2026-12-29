"""Inventory bundled license evidence. Presence is not redistribution clearance."""
from pathlib import Path
import zipfile,hashlib,csv,json,re,sys
base=Path('work/portable/in')
out=Path(sys.argv[1])
out.mkdir(exist_ok=True,parents=True)
rows={}
notices=[]
for file in ('app.zip','runtime.zip','scanners.zip'):
 with zipfile.ZipFile(base/file) as z:
  for member in z.infolist():
   path=Path(member.filename)
   if len(path.parts)<2 or path.parts[0] not in ('tools','runtime'):continue
   key='/'.join(path.parts[:2])
   entry=rows.setdefault(key,[0,0,0,''])
   entry[0]+=1
   entry[1]+=member.file_size
   if re.match(r'^(licen[cs]e|copying|notice|copyright|third[-_ ]?party)([._ -]|$)',path.name,re.I):
    entry[2]+=1
    notices.append([key,member.filename,hashlib.sha256(z.read(member)).hexdigest()])
   if len(path.parts)==3 and path.name=='source.json':
    src=json.loads(z.read(member))
    url=src.get('browser_download_url','')
    if url.startswith('https://github.com/'):entry[3]=url.split('?')[0]
with (out/'Component-review.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f)
 w.writerow(['Component','Files','Bytes','Notice candidates including dependencies','Source evidence','Redistribution review'])
 for key,row in sorted(rows.items()):w.writerow([key,*row,'Pending'])
 w.writerow(['WebView2.exe',1,(base/'WebView2.exe').stat().st_size,0,'Microsoft','Pending'])
with (out/'Notice-index.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f)
 w.writerow(['Component','Bundled path','SHA-256'])
 w.writerows(sorted(notices))
print(len(rows),'components plus WebView2',len(notices),'notice candidates')
