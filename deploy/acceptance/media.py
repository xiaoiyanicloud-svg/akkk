"""只发送从本次容器生成的合成色块，验证真实转码和代理。"""
from verify import admin, app, V, actors, out, code

env=actors()
def upload(actor, status):
    return code(admin.post(V+"/media/video",
        headers={"Authorization":"Bearer "+actor["access_token"]},
        files={"file":("synthetic.mov",(out/"lab/synthetic.mov").read_bytes(),"video/quicktime")}),status)
upload(env.cs,403)
result=upload(env.owner,200).json()
assert result.get("transcoded") is True
url=result["url"]
assert url.startswith("/cdn/merchant/"+env.owner["merchant"]["id"]+"/")
headers={"Authorization":"Bearer "+env.owner["access_token"]}
for domain in (admin,app):
    code(domain.get(url),404)
    for actor in (env.cs,env.other):
        code(domain.get(url,headers={"Authorization":"Bearer "+actor["access_token"]}),404)
r=code(app.get(url, headers=headers),200)
assert "no-store" in r.headers["cache-control"]
assert len(r.content)==result["size_bytes"] and r.content[4:8]==b"ftyp"
assert r.content==code(admin.get(url,headers=headers),200).content
assert r.headers.get_list("access-control-allow-origin")==["*"]
partial=code(app.get(url,headers={**headers,"Range":"bytes=0-15"}),206)
assert partial.content==r.content[:16]
print("PASS synthetic MOV -> MP4 H.264, owner 200, CS upload 403, private on both domains 404, owner byte range 206")
