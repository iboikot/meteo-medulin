import json,urllib.request,urllib.parse,base64,lzma
b=urllib.request.urlopen("https://marine-api.open-meteo.com/v1/marine?"+urllib.parse.urlencode(dict(latitude=44.75,longitude=13.9,hourly="sea_level_height_msl",start_date="2024-12-31",end_date="2027-01-06",timezone="GMT",cell_selection="sea")),timeout=120).read()
h=json.loads(b)["hourly"];R=[h["time"][0],h["sea_level_height_msl"]]
print("ESITO",len(R[1]),sum(x is None for x in R[1]))
z=base64.b64encode(lzma.compress(json.dumps(R).encode())).decode()
for i in range(0,len(z),3000):print("B64",z[i:i+3000])
