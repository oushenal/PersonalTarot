import re
s=open('src/data/card-text.js',encoding='utf-8').read()
for w in ['我','客人']:
    for m in re.finditer(w,s):
        print('\n--',w,'--'); print(s[max(0,m.start()-90):m.start()+120].replace('\\n',' '))
