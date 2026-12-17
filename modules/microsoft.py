import re
from curl_cffi import requests as requests
import random

# they blocked me from using deepseek so now i have to do this by hand

URL = "https://login.live.com"

user_agents = [	("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
		("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
		("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36"),
		("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36")]

ua = random.choice(user_agents)

securlheaders = {"User-Agent": ua,
		"Accept": "application/json",
		"Content-Type": "application/json; charset=UTF-8",
		"Origin": "https://login.live.com",
		"Referer": "https://login.live.com/",
		"Sec-Fetch-Dest": "empty",
		"Sec-Fetch-Mode": "cors",
		"Sec-Fetch-Site": "same-origin",
		"Priority": "u=0",
		"Te": "trailers"
}

securlbody = {"checkPhones": True,
		"country": "",
		"federationFlags": "3",
		"forceotclogin": False,
		"otclogindisallowed": False,
		"originalRequest": "",
		"isCookieBannerShown": False,
		"isFidoSupported": True,
		"isOtherIdpSupported": False,
		"isRemoteNGCSupported": True,
		"isSignup": False,
		"isExternalFederationDisallowed": False,
		"isFederationDisabled": False,
		"isReactLoginRequest": True,
		"isRemoteConnectSupported": False,
}

def stage1login():
	r = requests.get(URL, headers={"User-Agent": ua})

	match = re.search(r'"urlDfp"\s*:\s*"([^"]+)"', r.text)
	match2 = re.search(r'"urlGetCredentialType"\s*:\s*"([^"]+)"', r.text)
	match3 = re.search(r'"sFTTag":"<input[^>]*value=\\"([^"\\]+)', r.text)

	urlDfpt = match.group(1) if match else None
	urlCredentialType = match2.group(1) if match2 else None
	flowToken = match3.group(1) if match3 else None

	if urlDfpt is None or urlCredentialType is None:
		raise RuntimeError("couldn't find url?")
	if flowToken is None:
		raise RuntimeError("couldn't find flowtoken?")

	#print(urlDfpt)
	#print(urlCredentialType)
	#print(flowToken)
	return r.cookies.get_dict(), urlDfpt, urlCredentialType, flowToken

def stage2fpt():
	cookies, urlFpt, urlCredentialType, flowToken = stage1login()
	r = requests.get(urlFpt, headers={"User-Agent": ua})
	cookies.update(r.cookies.get_dict())
	return cookies, urlCredentialType, flowToken

def runit(phonenumber):
	cookies, urlCredentialType, flowToken = stage2fpt()

	securlbody["username"] = phonenumber
	securlbody["flowToken"] = flowToken
	securlbody["uaid"] = cookies["uaid"]

	securlheaders["Correlationid"] = cookies["uaid"]
	securlheaders["Client-Request-Id"] = cookies["uaid"]

	cookies["ChainedAuthProbe"] = "1:R"

	#print(f"url: {urlCredentialType}")
	#print(f"cookies: {cookies}")
	#print(f"headers: {securlheaders}")
	#print(f"data: {securlbody}")

	r = requests.post(urlCredentialType, cookies=cookies, headers=securlheaders, json=securlbody)

	data = r.json()
	#print(data)

	ifexists = data["IfExistsResult"] if "IfExistsResults" in data else None
	profile = []

	if ifexists in (0, 5, 6):
		accountexists = True
		profile = data
	if ifexists == 1:
		accountexists = False
	else:
		accountexists = False
	return accountexists, profile
