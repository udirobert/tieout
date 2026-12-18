import json, os, pathlib, time, urllib.request
base=pathlib.Path("/root/ple/runs/nebius-deepseek-v225-dc-chunk-256398d/tasks/data-center-site-model/environment/filesystem/frontier__DCBim__p6_002")
env={}
for line in pathlib.Path("/root/.ple-nebius-direct.env").read_text().splitlines():
    if "=" in line and not line.startswith("#"):
        k,v=line.split("=",1); env[k]=v
key=env.get("NEBIUS_API_KEY") or env.get("MODEL_API_KEY")
url="https://api.tokenfactory.nebius.com/v1/chat/completions"
tool={"type":"function","function":{"name":"write_file","description":"Write a complete file","parameters":{"type":"object","properties":{"path":{"type":"string"},"content":{"type":"string"}},"required":["path","content"],"additionalProperties":False}}}
parts=[]
for name in ["Task.md","agent_view.json","docs/ifc_contract.md","docs/example.ifc","submission/model.ifc"]:
    p=base/name
    parts.append(f"--- {name} ---\n"+p.read_text())
prompt=("\n".join(parts)+"\n\nYou are in a blind BIM evaluation. Produce the best complete final submission/model.ifc you can. Use write_file exactly once with path submission/model.ifc and the complete raw IFC STEP content. Do not explain.")
print("prompt_chars",len(prompt))
outdir=pathlib.Path("/tmp/nebius_ifc_probes"); outdir.mkdir(exist_ok=True)
for effort in ["none","low","high"]:
    body={"model":"deepseek-ai/DeepSeek-V4.1-Flash-1017","messages":[{"role":"user","content":prompt}],"tools":[tool],"tool_choice":"auto","max_completion_tokens":12000,"reasoning_effort":effort}
    req=urllib.request.Request(url,data=json.dumps(body).encode(),headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"})
    t=time.time()
    try:
        with urllib.request.urlopen(req,timeout=240) as r:
            data=json.load(r)
    except Exception as e:
        print(json.dumps({"effort":effort,"error":type(e).__name__+":"+str(e)[:200]})); continue
    choice=data.get("choices",[{}])[0]
    msg=choice.get("message",{})
    usage=data.get("usage",{})
    calls=msg.get("tool_calls") or []
    args="".join((c.get("function") or {}).get("arguments") or "" for c in calls)
    valid=False; content_len=0; path=""
    try:
        parsed=json.loads(args) if args else {}
        valid=True; content_len=len(parsed.get("content") or ""); path=parsed.get("path") or ""
        (outdir/f"{effort}.ifc").write_text(parsed.get("content") or "")
    except Exception as e:
        (outdir/f"{effort}.args.txt").write_text(args)
    out={"effort":effort,"sec":round(time.time()-t,2),"finish":choice.get("finish_reason"),"content_len":len(msg.get("content") or ""),"tool_calls":len(calls),"completion_tokens":usage.get("completion_tokens"),"prompt_tokens":usage.get("prompt_tokens"),"reasoning_tokens":((usage.get("completion_tokens_details") or {}).get("reasoning_tokens")),"tool_args_len":len(args),"args_valid_json":valid,"ifc_chars":content_len,"path":path}
    print(json.dumps(out,separators=(",",":")))
