import json, pathlib, time, urllib.request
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
    parts.append(f"--- {name} ---\n"+(base/name).read_text())
prompt=("\n".join(parts)+"\n\nUse write_file exactly once with path /tmp/ple_work/generate_model.py containing a complete Python generator script. The script must parse agent_view.json, compute a feasible layout and networks, and serialize valid IFC4 STEP to submission/model.ifc using only the Python standard library. Do not explain.")
variants=[
 ("glm_default","zai-org/GLM-5.3-Flash",{}),
 ("glm_none","zai-org/GLM-5.3-Flash",{"reasoning_effort":"none"}),
 ("gptoss_low","openai/gpt-oss-120b",{"reasoning_effort":"low"}),
 ("gptoss_none","openai/gpt-oss-120b",{"reasoning_effort":"none"}),
]
for label,model,extra in variants:
    body={"model":model,"messages":[{"role":"user","content":prompt}],"tools":[tool],"tool_choice":"auto","max_completion_tokens":4000,**extra}
    req=urllib.request.Request(url,data=json.dumps(body).encode(),headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"})
    t=time.time()
    try:
        with urllib.request.urlopen(req,timeout=240) as r: data=json.load(r)
    except Exception as e:
        print(json.dumps({"label":label,"error":type(e).__name__+":"+str(e)[:240]})); continue
    pathlib.Path(f"/tmp/nebius_{label}_raw.json").write_text(json.dumps(data))
    choice=data.get("choices",[{}])[0]; msg=choice.get("message",{}); usage=data.get("usage",{})
    calls=msg.get("tool_calls") or []
    args="".join((c.get("function") or {}).get("arguments") or "" for c in calls)
    try:
        parsed=json.loads(args); valid=True; clen=len(parsed.get("content") or "")
    except Exception: valid=False; clen=0
    reasoning=msg.get("reasoning") or msg.get("reasoning_content") or ""
    out={"label":label,"sec":round(time.time()-t,2),"finish":choice.get("finish_reason"),"content_len":len(msg.get("content") or ""),"reasoning_len":len(reasoning),"tool_calls":len(calls),"completion_tokens":usage.get("completion_tokens"),"reasoning_tokens":((usage.get("completion_tokens_details") or {}).get("reasoning_tokens")),"tool_args_len":len(args),"args_valid_json":valid,"script_chars":clen}
    print(json.dumps(out,separators=(",",":")))
