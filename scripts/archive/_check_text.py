import re
s=open('src/data/card-text.js',encoding='utf-8').read()
for w in ['我','朋友','有一次','案例','阿伦','客人','她来','他来找']:
    print(w, len(re.findall(w,s)))
for m in re.finditer(r'"(major-\d\d|cups-\d\d|pentacles-\d\d|swords-\d\d|wands-\d\d)": \{(.*?)\n  \}',s,re.S):
    body=m.group(2)
    if len(body)<200: print('SHORT',m.group(1),len(body))
