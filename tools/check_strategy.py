"""Validate Strata strategy/1 artifacts without importing or running strategy code."""
import argparse
import ast
import json
import math
import re
import sys
import zipfile
from decimal import Decimal
from pathlib import Path

VERSION = "strata.strategy/1"
BARS = {"1m":60, "3m":180, "5m":300, "15m":900, "30m":1800, "1H":3600,
        "2H":7200, "4H":14400, "6H":21600, "12H":43200, "1D":86400, "1W":604800}
TYPES = {"integer":(int,), "number":(int,float), "boolean":(bool,), "string":(str,)}
FORBIDDEN = {"requests", "aiohttp", "httpx", "urllib", "http", "socket", "websocket",
             "websockets", "ccxt", "okx", "nexus", "subprocess", "sqlite3"}

def check(condition, message):
    if not condition:
        raise ValueError(message)

def fields(d, names):
    keys=set(names.split())
    check(type(d) is dict and set(d)==keys, "字段不符合规范，应为 "+names)

def decode(raw):
    def pairs(kv):
        d=dict(kv)
        check(len(d)==len(kv), "重复 JSON 字段")
        return d
    data=json.loads(raw.decode("utf-8-sig"),object_pairs_hook=pairs)
    json.dumps(data,allow_nan=False)
    return data

def positive(x):
    return type(x) is int and x>0

def numeric(x):
    return type(x) in (int,float) and math.isfinite(x)

def text(x,n):
    return type(x) is str and x.strip() and len(x)<=n

def params(m,p):
    schema=m["param_schema"]
    check(type(schema) is dict and type(p) is dict and schema.keys()==p.keys(),"params 与 param_schema 的键不符")
    for k,r in schema.items():
        check(k and type(r) is dict and set(r)<={"type","min","max","enum"}, "参数声明无效 "+k)
        t=r.get("type")
        check(t in TYPES and type(p[k]) in TYPES[t],"参数类型无效 "+k)
        def valid(v):
            if type(v) not in TYPES[t]:
                return False
            for key in ("min","max"):
                if key in r and (not numeric(r[key]) or not numeric(v)):
                    return False
            return r.get("min",v)<=v<=r.get("max",v)
        check(valid(p[k]),"参数范围无效 "+k)
        if "enum" in r:
            check(type(r["enum"]) is list and all(valid(v) for v in r["enum"]) and p[k] in r["enum"],"枚举无效 "+k)

def manifest(m):
    fields(m,"contract id name version entry symbol allowed_symbols bar allowed_bars lookback params param_schema")
    check(m["contract"]==VERSION and m["entry"]=="strategy.py","契约或入口错误")
    check(re.fullmatch("[a-z0-9_]{1,64}",m["id"]) and text(m["name"],64),"策略 id 或名称无效")
    check(re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+",m["version"]),"版本号应为三个整数")
    check(positive(m["lookback"]),"lookback 应为正整数")
    for k in ("bar","symbol"):
        values=m["allowed_"+k+"s"]
        check(type(values) is list and m[k] in values and len(values)==len(set(values)),k+" 选择无效")
        for value in values:
            check(value in BARS if k=="bar" else re.fullmatch("[A-Z0-9]{1,28}/USDT:PERP",value),k+" 格式无效")
    params(m,m["params"])

def source(name,raw):
    tree=ast.parse(raw,filename=name)
    if name=="strategy.py":
        fs=[f for f in tree.body if isinstance(f,(ast.FunctionDef,ast.AsyncFunctionDef)) and f.name=="on_bar"]
        check(len(fs)==1 and isinstance(fs[0],ast.FunctionDef),"需要唯一同步入口 on_bar(context)")
        a=fs[0].args
        check(len(a.args)==1 and a.args[0].arg=="context" and not (a.vararg or a.kwarg or a.kwonlyargs or a.posonlyargs or a.defaults),"入口必须为 on_bar(context)")
    for node in ast.walk(tree):
        if isinstance(node,ast.Import):
            names=[a.name for a in node.names]
        elif isinstance(node,ast.ImportFrom):
            names=[node.module or ""]
        else:
            names=[]
        for module in names:
            check(module.split(".")[0] not in FORBIDDEN,f"{name} 不应直接导入 {module}")
        if isinstance(node,ast.Constant) and type(node.value) is str:
            check(not re.search(r"STRATA_API_|STRATA_ORDER_INTENT_URL|/api/v5|127\.0\.0\.1",node.value),name+" 出现平台绑定")

def package(path):
    if path.is_dir():
        items=[f for f in path.rglob("*") if f.is_file() and "__pycache__" not in f.parts]
        check(all(not f.is_symlink() and f.resolve().is_relative_to(path.resolve()) for f in items),"不支持外部链接")
        data={f.relative_to(path).as_posix():f.read_bytes() for f in items if f.suffix in (".py",".json")}
        names=[f.relative_to(path).as_posix() for f in items]
    else:
        with zipfile.ZipFile(path) as archive:
            items=[i for i in archive.infolist() if not i.is_dir()]
            check(len(items)<=3000 and sum(i.file_size for i in items)<=150*1024**2,"超过检查工具的解包限制")
            names=[i.filename for i in items]
            data={n:archive.read(n) for n in names if n.endswith((".py",".json"))}
    check(len(set(n.casefold() for n in names))==len(names),"文件名重复")
    for name in names:
        check(not set(name.split("/")) & {"",".",".."} and not re.search(r"[:\\]",name),"路径无效")
        check(name in ("strategy.py","strata.json") or name.startswith(("logic/","model/")),"包内多余文件 "+name)
        check(not name.lower().endswith((".exe",".dll",".bat",".cmd",".ps1",".zip",".pyc",".pyd",".sqlite",".db",".env")),"包内不允许 "+name)
    check({"strata.json","strategy.py"}<=data.keys(),"根部需要 strata.json 和 strategy.py")
    m=decode(data["strata.json"])
    manifest(m)
    for name,raw in data.items():
        if name.endswith(".py"):
            source(name,raw)
    return m

def decimal(v):
    check(type(v) is str and re.fullmatch(r"[0-9]+(?:\.[0-9]+)?",v),"请使用无符号十进制字符串")
    return Decimal(v)

def context(m,c):
    fields(c,"contract symbol bar params bars position")
    check(c["contract"]==VERSION and c["symbol"] in m["allowed_symbols"] and c["bar"] in m["allowed_bars"],"上下文不匹配")
    params(m,c["params"])
    check(type(c["bars"]) is list and len(c["bars"])==m["lookback"],"窗口长度错误")
    span=BARS[c["bar"]]*1000
    previous=None
    for row in c["bars"]:
        fields(row,"open_ms close_ms open high low close volume")
        start,end=row["open_ms"],row["close_ms"]
        anchor=345600000 if c["bar"]=="1W" else 0
        check(type(start) is int and type(end) is int and end-start==span and (start-anchor)%span==0 and
              (previous is None or start==previous),"K 线时间不连续或未对齐")
        previous=end
        o,h,l,x,v=[decimal(row[k]) for k in ("open","high","low","close","volume")]
        check(0<l<=min(o,x)<=max(o,x)<=h and v>=0,"价格或成交量错误")
    p=c["position"]
    fields(p,"side base_qty avg_price opened_ms entry_signal_ms held_bars")
    check(type(p["held_bars"]) is int and p["held_bars"]>=0,"持仓周期无效")
    if p["side"]=="flat":
        check(p["base_qty"]=="0" and p["held_bars"]==0 and p["avg_price"] is p["opened_ms"] is p["entry_signal_ms"] is None,"空仓字段不一致")
    else:
        check(p["side"] in ("long","short") and decimal(p["base_qty"])>0 and decimal(p["avg_price"])>0,"仓位无效")
        t=p["entry_signal_ms"]
        check(type(t) is int and type(p["opened_ms"]) is int and t<=p["opened_ms"]<=previous and
              previous-t==span*p["held_bars"],"持仓时间无效")

def decision(c,d):
    action=d["action"]
    opening=action in ("open_long","open_short")
    fields(d,"action fraction reason" if opening else "action reason")
    flat=c["position"]["side"]=="flat"
    check(text(d["reason"],160),"原因无效")
    if opening:
        check(flat and numeric(d["fraction"]) and 0<d["fraction"]<=1,"开仓条件或比例无效")
    else:
        check(action=="hold" or action=="close" and not flat,"动作或仓位不符")

def main():
    ap=argparse.ArgumentParser(description="仅静态检查，不导入或启动策略")
    ap.add_argument("package",type=Path)
    ap.add_argument("--context",type=Path)
    ap.add_argument("--decision",type=Path)
    args=ap.parse_args()
    try:
        m=package(args.package)
        if args.context:
            c=decode(args.context.read_bytes())
            context(m,c)
        if args.decision:
            check(args.context,"验证输出需要 --context")
            decision(c,decode(args.decision.read_bytes()))
    except (OSError,ValueError,SyntaxError,KeyError,TypeError,RuntimeError,OverflowError,zipfile.BadZipFile) as exc:
        sys.exit("FAIL "+str(exc))
    print("PASS",VERSION,m["id"],m["version"],"· 仅静态检查，未执行策略")

if __name__=="__main__":
    main()
