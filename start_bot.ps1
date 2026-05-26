$dir = "C:\Users\杨超\weixin-ClawBot-API"
cd $dir
$proc = Start-Process -FilePath "D:\python\python.exe" -ArgumentList "-u `"$dir\bot.py`"" -WindowStyle Hidden
"Bot PID: $($proc.Id) | 日志: $dir\bot.log"
