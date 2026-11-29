$p='塔罗\scripts\qa_v6_final.mjs'
$c=Get-Content -LiteralPath $p -Raw
$c=$c.Replace("await send('Page.enable'); await send('Runtime.enable');`nawait send('Page.navigate',{url:URL}); await sleep(3000);","await send('Page.enable'); await send('Runtime.enable'); await send('Network.enable'); await send('Network.setCacheDisabled',{cacheDisabled:true});`nawait send('Page.navigate',{url:URL}); await sleep(3000);")
Set-Content -LiteralPath $p -Value $c -Encoding utf8
