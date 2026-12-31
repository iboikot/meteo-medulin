import urllib.request,base64,lzma
b=urllib.request.urlopen("https://api.open-meteo.com/v1/forecast?latitude=44.82,44.9,45.12,45.41,45.45,45.54,45.64,45.81,45.9,45.79,45.71,45.67,45.67&longitude=13.93,13.9,13.84,13.66,13.65,13.75,13.84,13.52,13.31,12.83,12.61,12.24,11.93&hourly=temperature_2m,dew_point_2m,precipitation,snowfall,weather_code,wind_gusts_10m,visibility&forecast_days=6&timezone=Europe%2FRome",timeout=90)
print("ESITO cors",b.headers.get("access-control-allow-origin"));b=b.read()
z=base64.b64encode(lzma.compress(b)).decode()
for i in range(0,len(z),3000):print("B64",z[i:i+3000])
