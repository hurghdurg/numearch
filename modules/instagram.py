import json
import random
import time
import uuid
import requests
import re, sys
from curl_cffi import requests as crequests

# this was made with ai assistance cause i HATE web related stuff and PoWs and whatever else!!!
# (i pasted the requests into a chatbot and forced it to give me the right answers until it did)
# junk code but it works at the time of writing so WHO CARES ???

IGURL = "https://www.instagram.com/"

user_agents = [	("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
		("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
		("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36"),
		("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36")]

TOKEN_PATTERNS = {"lsd": [r'"LSD",\[\],\{"token":"([^"]+)"'],
		"csrf": [r'"csrf_token"\s*:\s*"([^"]+)"', r'"csrf"\s*:\s*"([^"]+)"']
}

def extract_all(html: str) -> dict:
    tokens = {}
    for name, patterns in TOKEN_PATTERNS.items():
        val = ""
        for p in patterns:
            m = re.search(p, html)
            if m:
                val = m.group(1)
                break
        tokens[name] = val
    return tokens

def fetch(session, url):
    try:
        r = session.get(url, timeout=20)
    except Exception as e:
        return None, f"error: {e}"
    body = re.search(r"<body[^>]*>", r.text)
    return extract_all(r.text)

tempsession = crequests.Session(impersonate="firefox")
temp = fetch(tempsession, IGURL)
# print(temp)

GRAPHQL_URL = "https://www.instagram.com/api/graphql"

LSD = temp["lsd"]
CSRF = temp["csrf"]

COOKIES = {
    "csrftoken": CSRF,
    "ig_did": str(uuid.uuid4()).upper(),
}


DOC_ID_CHALLENGE = "27729863049988601"
DOC_ID_SEARCH = "29390332890577677"

HEADERS_BASE = {
    "user-agent": random.choice(user_agents),
    "x-csrftoken": CSRF,
    "x-fb-lsd": LSD,
}

BODY_BASE = {
    "lsd": LSD,
}

def solve_lox_pow(base_hex, modulus_hex, iterations):
    b = int(base_hex, 16)
    n = int(modulus_hex, 16)
    if not (1 <= iterations <= 3_100_000):
        raise ValueError(f"Invalid timelock iteration count: {iterations}")
    if n % 2 == 0:
        raise ValueError("Modulus is even - invalid challenge")
    if b >= n:
        raise ValueError("base >= modulus - invalid challenge")
    return format(pow(b, 1 << iterations, n), "x")

def _post(headers, body):
    r = crequests.post(GRAPHQL_URL, headers=headers, cookies=COOKIES, data=body, impersonate="chrome", timeout=15)
    r.raise_for_status()
    return r.json()

def _is_rate_limited(data):
    for err in data.get("errors", []) or []:
        if err.get("code") == 1675004:
            return True
    return False

def fetch_challenge(): # ScriptedTimelockChallengeQuery
    body = dict(BODY_BASE)
    body["doc_id"] = DOC_ID_CHALLENGE

    headers = dict(HEADERS_BASE)

    data = _post(headers, body)
    if _is_rate_limited(data):
        raise RuntimeError("rate_limited")
    if "errors" in data:
        raise RuntimeError(f"Challenge query failed: {data['errors']}")
    return data["data"]["caa_account_recovery_content"]["lox_pow_challenge"]

def submit(challenge, solution, search_query): # CAAIGAccountSearchViewQuery
    params = {
        "account_recovery_entry_point": None,
        "event_request_id":             str(uuid.uuid4()),
        "is_threads":                   False,
        "lox_pow_mac":                  challenge["mac"],
        "lox_pow_solution":             solution,
        "lox_pow_token":                challenge["token"],
        "next_uri":                     "",
        "search_query":                 search_query,
        "waterfall_id":                 str(uuid.uuid4()),
    }

    body = dict(BODY_BASE)
    body["variables"] = json.dumps({"params": params}, separators=(",", ":"))
    body["doc_id"] = DOC_ID_SEARCH

    headers = dict(HEADERS_BASE)

    return _post(headers, body)

def run_once(pnumb):
    #print("fetching challenge...")
    chal = fetch_challenge()
    #print(f"base:    {chal['base']}")
    #print(f"mac:     {chal['mac']}")
    #print(f"expires: {chal['expires_at'] - int(time.time())}s from now")

    #print("solving pow...")
    t0 = time.perf_counter()
    solution = solve_lox_pow(chal["base"], chal["modulus"], chal["iterations"])
    #print(f"    solved in {(time.perf_counter() - t0) * 1000:.1f} ms")

    #print("submitting...")
    return submit(chal, solution, pnumb)

def runit(pnumb):
	resp = run_once(pnumb)
	if _is_rate_limited(resp):
		raise RuntimeError("rate_limited")
	#print("response:")
	jsonresp = json.dumps(resp, indent=4)
	#print(jsonresp)
	profile = resp["data"]["caa_ar_ig_account_search"]["profiles"]
	if profile:
		accountexists = True
	else:
		accountexists = False
	#print(accountexists)
	return accountexists, profile
