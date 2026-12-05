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

# Copy dat file soulja boy

FBURL = "https://www.facebook.com/"

user_agents = [	("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
		("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
		("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36"),
		("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36")]

TOKEN_PATTERNS = {"lsd": [r'"LSD",\[\],\{"token":"([^"]+)"']}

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

tempsession = crequests.Session(impersonate="chrome")
temp = fetch(tempsession, FBURL)

GRAPHQL_URL = "https://www.facebook.com/api/graphql/"

LSD = temp["lsd"]

#COOKIES = {
	#"datr": "",
	#"sb":   "",
	#"wd":   ""
#}

DOC_ID_SEARCH = "29171984492451196"

HEADERS_BASE = {
	"user-agent": random.choice(user_agents),
	"X-FB-LSD": LSD,
}

BODY_BASE = {
	"lsd": LSD,
	"doc_id": DOC_ID_SEARCH,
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
	r = crequests.post(GRAPHQL_URL, headers=headers, data=body, impersonate="chrome", timeout=15)
	r.raise_for_status()
	return r.json()

def _is_rate_limited(data):
	for err in data.get("errors", []) or []:
		if err.get("code") == 1675004:
			return True
	return False

def fetch_challenge():
        body = dict(BODY_BASE)
#        body["doc_id"] = DOC_ID_CHALLENGE

        headers = dict(HEADERS_BASE)

        data = _post(headers, body)
        if _is_rate_limited(data):
                raise RuntimeError("rate_limited")
        if "errors" in data:
                raise RuntimeError(f"Challenge query failed: {data['errors']}")
        return data["data"]["caa_account_recovery_content"]["lox_pow_challenge"]


def submit(challenge, solution, search_query): # CAAFBAccountSearchViewQuery
	if challenge != 0:
		params = {
			#"event_request_id": str(uuid.uuid4()),
			"context": "recover",
			"friend_name": "",
			"lox_pow_mac": challenge["mac"],
	                "lox_pow_solution": solution,
	                "lox_pow_token": challenge["token"],
			"search_query": search_query,
			#"waterfall_id": str(uuid.uuid4()),
		}

		body = dict(BODY_BASE)
		body["variables"] = json.dumps({"params": params}, separators=(",", ":"))
		body["doc_id"] = DOC_ID_SEARCH

		headers = dict(HEADERS_BASE)

		return _post(headers, body)
	else:
		params = {
			#"event_request_id": str(uuid.uuid4()),
			"context": "recover",
			"friend_name": "",
			#"lox_pow_mac": challenge["mac"],
			#"lox_pow_solution": solution,
			#"lox_pow_token": challenge["token"],
			"search_query": search_query,
			#"waterfall_id": str(uuid.uuid4()),
		}

		body = dict(BODY_BASE)
		body["variables"] = json.dumps({"params": params}, separators=(",", ":"))
		body["doc_id"] = DOC_ID_SEARCH

		headers = dict(HEADERS_BASE)

		return _post(headers, body)

def run_once(pnumb):
	test = submit(0, 0, pnumb)
	#print(test)
	challenge = test["data"]["caa_ar_fb_account_search"].get("fb_web_ar_lox_pow_challenge")
	if challenge is not None:
		base = test["data"]["caa_ar_fb_account_search"]["fb_web_ar_lox_pow_challenge"]["base"]
		modulus = test["data"]["caa_ar_fb_account_search"]["fb_web_ar_lox_pow_challenge"]["modulus"]
		iterations = test["data"]["caa_ar_fb_account_search"]["fb_web_ar_lox_pow_challenge"]["iterations"]
		solution = solve_lox_pow(base, modulus, iterations)
		result = submit(challenge, solution, pnumb)
		#print(result)
		return result
	else:
		return result

def runit(pnumb):
	resp = run_once(pnumb)
	if _is_rate_limited(resp):
		raise RuntimeError("rate_limited")
	#print("response:")
	jsonresp = json.dumps(resp, indent=4)
	#print(jsonresp)
	profile = resp["data"]["caa_ar_fb_account_search"]["accounts"]

	profiles = []

	if profile:
		accountexists = True
		for account in profile:
			profiles.append({
			"name": account.get("name"),
			"pfp": account.get("profile_pic_url")})
		#print(profiles)
	else:
		accountexists = False
	#print(accountexists)
	return accountexists, profiles
