"""Read-only download of all products from Shopify into page1.json, page2.json, ... for build.py.

Usage: python3 fetch.py <output dir>
Env: SHOPIFY_CLIENT_ID, SHOPIFY_CLIENT_SECRET (Dev Dashboard app, scopes read_products + read_inventory)
"""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request

SHOP = "little-giant-bg.myshopify.com"  # fixed on purpose: never read another store
API = "2026-10"
QUERY = """query($first:Int!,$after:String){ shop{ myshopifyDomain } products(first:$first, after:$after){
pageInfo{hasNextPage endCursor} nodes{ status variants(first:50){ pageInfo{hasNextPage} nodes{ sku price inventoryQuantity } } } } }"""


def post(url, body, headers, tries=4):
    for n in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=body, headers=headers), timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if n == tries - 1 or (e.code != 429 and e.code < 500):
                sys.exit(f"Shopify HTTP {e.code} at {urllib.parse.urlsplit(url).path}: {e.read().decode('utf-8', 'replace')[:300]}")
        except (urllib.error.URLError, TimeoutError) as e:
            if n == tries - 1:
                sys.exit(f"Shopify connection failed: {e}")
        time.sleep(5 * (n + 1))


def main(outdir):
    form = urllib.parse.urlencode({
        "grant_type": "client_credentials",
        "client_id": os.environ["SHOPIFY_CLIENT_ID"].strip(),
        "client_secret": os.environ["SHOPIFY_CLIENT_SECRET"].strip(),
    }).encode()
    token = post(f"https://{SHOP}/admin/oauth/access_token", form,
                 {"Content-Type": "application/x-www-form-urlencoded", "Accept": "application/json"})["access_token"]
    headers = {"Content-Type": "application/json", "X-Shopify-Access-Token": token}
    after, page, stock = None, 0, 0
    while True:
        body = json.dumps({"query": QUERY, "variables": {"first": 100, "after": after}}).encode()
        res = post(f"https://{SHOP}/admin/api/{API}/graphql.json", body, headers)
        if res.get("errors") or not res.get("data"):
            sys.exit(f"Shopify GraphQL error: {res.get('errors')}")
        if res["data"]["shop"]["myshopifyDomain"] != SHOP:
            sys.exit("Wrong Shopify store, stopping")
        products = res["data"]["products"]
        for p in products["nodes"]:
            if p["variants"]["pageInfo"]["hasNextPage"]:
                sys.exit("A product has more than 50 variants, data would be incomplete")
            stock += sum(max(v["inventoryQuantity"] or 0, 0) for v in p["variants"]["nodes"])
        page += 1
        with open(os.path.join(outdir, f"page{page}.json"), "w", encoding="utf-8") as f:
            json.dump({"data": {"products": products}}, f)
        if not products["pageInfo"]["hasNextPage"]:
            break
        after = products["pageInfo"]["endCursor"]
    if stock == 0:
        sys.exit("Total stock is 0, refusing to continue")
    print(f"pages {page}, total stock {stock}")


if __name__ == "__main__":
    main(sys.argv[1])
