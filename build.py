import json, sys
ROWS = """1;16113-440;2234.21;418;-
2;16117-440;2669.03;498;-
3;16522EN-801;3151.39;588;-
4;16526EN-801;3558.71;664;-
5;16336EN;3559.77;666;-
6;16332EN;2394.77;568;-
7;16337EN;2304.59;430;-
9;10210BAEN;970.07;181;-
10;11903EN;979;196;-
11;15364EN;812.44;152;-
12;10111;407.32;76;-
13;15365EN;995;178;-
14;10310BAEN;1189.25;222;-
15;10410BAEN;1473.86;275;-
16;10510BAEN;1499;327;-
17;15366EN;1175.9;220;-
18;15368EN;1688.24;315;-
19;15125EN;1833.34;343;-
20;15426EN;2969.16;554;-
21;15413EN;1881.18;351;-
22;15417EN;2154.52;402;-
23;15422EN;2583.28;482;-
24;13117-801;2685.11;501;-
25;11813;2320.66;433;-
26;13580EN-071;1726.43;323;-
27;13610EN-071;1913.34;357;-
28;13814EN-071;2405.25;450;-
29;11904EN;1318.44;246;-
30;11902EN;871.24;163;-
31;16337EN-018;2987.86;559;-
32;16332EN-018;3313.9;620;-
33;16336EN-018;3998.06;785.83;-
34;15186EN;1063.65;199;-
35;15185EN;865.89;162;-
36;15184EN;764.34;143;-
37;11953;809.28;151;-
38;16122-440;3253.22;607;-
39;13936-071;3215.7;600;-
42;26999;262.62;49;-
44;15097;326.93;61;-
45;15517EN;2476.09;462;-
46;13122-801;3237.14;604;-
48;17216EN;4769.95;890;H
50;17107EN;3049.56;569;-
51;16122-440;-;607;-
52;17220EN;5825.78;1087;H
53;15522EN;3129.95;584;-
54;13126-801;4019.63;750;-
55;16817-875;3392.56;633;-
56;15526EN;3628.38;677;-
57;17224EN;6463.56;1206;H
58;16822-875;3880.28;724;-
59;16826-875;4555.57;850;-
60;15165-001;1007.59;188;-
61;11903EN;1050.46;196;-
62;17228EN;7380.03;1377;H
63;10310BAEN;1189.81;222;-
64;10510BAEN;1752.56;327;-
65;11933EN;1355.95;253;-
66;11934EN;1672.16;312;-
69;13470-001;-;266;-
72;13946;3815.96;712;-
74;13948;4684.2;874;-
75;17102-003;3210.34;599;-
91;15050-901;356.94;66.6;-
93;15012-406;326.93;61;-
94;11069;294.77;55;-
16517801;16517EN-801;1685;473;-
95;19304EN;2581.96;-;-
8;-;22438.31;4198;C
40;-;24396.44;4552;C
41;-;7862.39;1467;C
47;-;6442.12;1202;C
49;-;30677.78;5724;C"""
# HU: 28/61 duplicate PNK, 51/69 not on HU; HU_NOPRICE = Shopify price outside eMAG HU min/max, update stock+status only
HU_SKIP={"28","61","51","69","95"}  # 95 Fortress 4 trepte: RO only (Dec 2026)
HU_NOPRICE={"54","55","58","59","65","66","72","74","94"}
# Discontinued: offer deactivated on eMAG RO (stock 0, status 0)
RO_OFF={"71"}  # DS-XL Double Sided - no longer sold (Dec 2026)
nodes=[]
for f in sys.argv[1:]:
    t=open(f).read(); i=t.index('{"data"'); d,_=json.JSONDecoder().raw_decode(t[i:]); nodes+=d["data"]["products"]["nodes"]
v={}
for p in nodes:
    if p.get("status","ACTIVE")!="ACTIVE": continue
    for x in p["variants"]["nodes"]:
        s=(x["sku"] or "").strip()
        if s: v[s]=(max(int(x["inventoryQuantity"] or 0),0), float(x["price"]))
out={"ro":[],"bg":[],"hu":[]}
for line in ROWS.strip().split("\n"):
    oid,sku,ro,bg,flag=line.split(";")
    if sku=="-": q,pr=0,None
    elif sku in v: q,pr=v[sku]
    else: continue
    if flag=="C": q=0
    if ro!="-": out["ro"].append(f"<product><id>{oid}</id><stock>{q}</stock><sale_price>{ro}</sale_price></product>")
    if bg!="-": out["bg"].append(f"<product><id>{oid}</id><stock>{q}</stock><sale_price>{bg}</sale_price></product>")
    if oid in HU_SKIP: continue
    if flag in ("H","C"):
        out["hu"].append(f"<product><id>{oid}</id><stock>0</stock><status>0</status></product>")
    elif pr is not None:
        huf=round(pr/1.2*361)
        if oid in HU_NOPRICE:
            out["hu"].append(f"<product><id>{oid}</id><stock>{q}</stock><status>1</status></product>")
        else:
            out["hu"].append(f"<product><id>{oid}</id><stock>{q}</stock><sale_price>{huf}</sale_price><status>1</status></product>")
for oid in RO_OFF:
    out["ro"].append(f"<product><id>{oid}</id><stock>0</stock><status>0</status></product>")
for m,rows in out.items():
    open(f"emag-{m}.xml","w",encoding="utf-8").write('<?xml version="1.0" encoding="UTF-8"?>\n<products>\n'+"\n".join(rows)+"\n</products>\n")
    print(m,len(rows))
