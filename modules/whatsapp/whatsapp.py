

# took the info from here... so much ai stuff.. whatever, other info is scarce
# LIKE IM NOT USING AI AS A RESEARCH ASSISTANT or whatever
# im so brainrotted from ai... ugh..
# https://github.com/salykingleb/WA_REVERSE_2026

# quick update while writing this: i hope i NEVER have to update anything in here
# jesus christ its ALREADY a huge mess and im too lazy to like... unmess it up

from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography import x509
from cryptography.hazmat.primitives import serialization
from pathlib import Path
import secrets
import uuid
import base64
import hashlib
import struct
import hmac
import os
import requests
import random
import json
import phonenumbers
from xeddsa import priv_force_sign, ed25519_priv_sign

MODULE_DIR = Path(__file__).resolve().parent

URL = "https://v.whatsapp.net/v2/exist"
SERVER_PUBKEY = bytes.fromhex("8e8c0f74c3ebc5d7a6865c6c3c843856b06121cce8ea774d22fb6f122512302d")
classeshash = bytes.fromhex("ccfede6a2d4f0a4dfa6a417b81a0752b")
anotherhash = base64.b64decode("PkTwKSZqUfAUyR0rPQ8hYJ0wNsQQ3dW1+3SCnyTXIfEAxxS75FwkDf47wNv/c8pP3p0GXKR6OOQmhyERwx74fw1RYSU10I4r1gyBVDbRJ40pidjM41G1I1oN")
# the salt in the wa-reverse repo was wrong (5 missing chars or something
# had to pull it myself from the apk with jadx

headers = {"User-Agent": "WhatsApp/2.26.47.78 Android/11 Device/Android-Phone"}

android_id = secrets.token_hex(8)

def base64url(b):
	return base64.urlsafe_b64encode(b).rstrip(b'=').decode()

def to_url_hex(buffer: bytes) -> str:
    return "".join(f"%{b:02X}" for b in buffer)

def gen_pubkeyraw(priv):
	return priv.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)

def gen_token(logo, cert, phone):
	thingamajig = b'com.whatsapp' + logo
	key = hashlib.pbkdf2_hmac('sha1', thingamajig, anotherhash, 128, dklen=64)
	data = cert + classeshash + phone.encode("utf-8")
	mac = hmac.new(key, data, hashlib.sha1).digest()
	token = base64.b64encode(mac).decode("ascii")
	token = token.replace("+", "%2B").replace("/", "%2F").replace("=", "%3D")
	return token

def priv_raw(priv):
	return priv.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption())

id = to_url_hex(secrets.token_bytes(20)) #base64url(secrets.token_bytes(20))
fdid = str(uuid.uuid4())
expid = base64url(uuid.uuid3(uuid.NAMESPACE_DNS, android_id).bytes)

backup_token = to_url_hex(secrets.token_bytes(20))
aid = base64.b64encode(hashlib.sha256(android_id.encode()).digest()).decode()
access_session_id = base64url(uuid.uuid4().bytes)

identity_priv_bytes = priv_raw(X25519PrivateKey.generate())

e_regid = base64url(struct.pack('>I', secrets.randbelow(0x3FFF) + 1)) #secrets.randbelow(2147483646) + 1))
e_keytype = "BQ"
e_ident = base64url(gen_pubkeyraw(X25519PrivateKey.from_private_bytes(identity_priv_bytes)))

e_skey_val_raw = gen_pubkeyraw(X25519PrivateKey.generate())
e_skey_val = base64url(e_skey_val_raw)

e_skey_id = base64url((secrets.randbelow(1000) + 1).to_bytes(3, "big"))

e_skey_sig_raw = ed25519_priv_sign(priv_force_sign(identity_priv_bytes, False),
				b'\x05' + e_skey_val_raw,
				os.urandom(64))
e_skey_sig = base64url(e_skey_sig_raw)

authkey = base64url(gen_pubkeyraw(X25519PrivateKey.generate()))

# i HATE crypto related stuff

lg = "en" # language
lc = "US" # locale

offline_ab_exposure = ""

# maybe all of the following is unneeded and boilerplate

#pid = random.randint(4000, 20000) # process id
#mcc = 000 # empty
#mnc = 000 # empty
#sim_mcc = 000 # empty
#sim_mnc = 000 # empty
#sim_operator_name = "" # empty
#network_operator_name = "" # empty
#network_radio_type = 1 # 1 - wi-fi
#rc = 0 # release channel
#hasinrc = 0 # i dont even know
#db = 0 # dev mode disabled
#mistyped = 7 # no phone permission
#simnum = 1

#cc = countrycode
#var_in = phonenumber_nocountrycode

def generate_enc(plaintext):
	newpriv = X25519PrivateKey.generate()
	newpub = gen_pubkeyraw(newpriv)

	shared = newpriv.exchange(X25519PublicKey.from_public_bytes(SERVER_PUBKEY))

	thing = AESGCM(shared).encrypt(b"\x00" * 12, plaintext, None)

	return base64url(newpub + thing)

def sendrequest(cc, var_in, token):
	tparams = {"cc": cc,
		"in": var_in,
		"lg": lg,
		"lc": lc,
		"id": id,
		"token": token,
#		"backup_token": backup_token,
#		"access_session_id": access_session_id,
#		"mistyped": mistyped,
#		"offline_ab_exposure": offline_ab_exposure,
#		"fdid": fdid,
#		"expid": expid,
#		"network_radio_type": network_radio_type,
#		"simnum": simnum,
#		"hasinrc": hasinrc,
#		"pid": pid,
#		"rc": rc,
		"e_ident": e_ident,
		"e_regid": e_regid,
		"e_keytype": e_keytype,
		"e_skey_id": e_skey_id,
		"e_skey_val": e_skey_val,
		"e_skey_sig": e_skey_sig,
		"authkey": authkey}
	plaintext = "&".join(f"{k}={v}" for k, v in tparams.items()).encode()
	enc = generate_enc(plaintext)

	r = requests.get(URL, params={"ENC": enc}, headers=headers)
	#print(r.text)
	return r

cert_path = MODULE_DIR / "cert.pem"
with open(cert_path, "rb") as f:
	cert = x509.load_pem_x509_certificate(f.read()).public_bytes(serialization.Encoding.DER)

logo_path = MODULE_DIR / "about_logo.png"
with open(logo_path, "rb") as f:
	logo = f.read()

def runit(pnumb):
	parsednumber = phonenumbers.parse(pnumb)

	cc = f"{parsednumber.country_code}"
	phone = f"{parsednumber.national_number}"
	token = gen_token(logo, cert, phone)

	resp = sendrequest(cc, phone, token)
	respdata = resp.json()
	#print(respdata)
	profile = []
	accountexists = False

	if respdata.get("cli_cc"):
		accountexists = True
		#print(respdata["cli_cc"])
	if respdata.get("recommended_method"):
		accountexists = True
		#print(respdata["recommended_method"])
	if respdata.get("wa_old_device_name"):
		accountexists = True
		profile.append(respdata["wa_old_device_name"])
		#print(profile)
	return accountexists, profile
