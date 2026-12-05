import json
import os
import requests
import phonenumbers
import argparse
import importlib
import pkgutil
import modules
from phonenumbers import carrier, geocoder, timezone

loaded_modules = []

for loader, mname, is_pkg in pkgutil.walk_packages(modules.__path__, prefix="modules."):
	if is_pkg: continue
	module = importlib.import_module(mname)
	loaded_modules.append(module)

print("- numearch - phone number search -")
print("? github: hurghdurg/numearch\n")

parser = argparse.ArgumentParser(description="search for phone number details")

parser.add_argument("number", help="phone number to search in international format")

args = parser.parse_args()

if args.number is not None:
	parsed_number = phonenumbers.parse(args.number, None)
	is_valid = phonenumbers.is_valid_number(parsed_number)
	country = geocoder.description_for_number(parsed_number, 'en')
	carrier = carrier.name_for_number(parsed_number, 'en')
	number_type = phonenumbers.PhoneNumberType.to_string(phonenumbers.number_type(parsed_number))

	resultsfile = f"{args.number}_results.json"

	print(f"Valid: {is_valid}")
	print(f"Country: {country}")
	print(f"Carrier: {carrier}")
	print(f"Number type: {number_type}\n ")

	if is_valid is False:
		raise RuntimeError("Invalid phone number")

	results = {"number_info":
			{
			"valid": is_valid,
			"country": country,
			"carrier": carrier,
			"type": number_type
			},
		"platforms": {}
		}

	for module in loaded_modules:
		r = module.runit(args.number)
		name = module.__name__.split(".")[-1]
		print(f"{name}: {r[0]}")
		results["platforms"][name] = {
			"found": r[0],
			"accounts": r[1] if len(r) > 1 else []
		}
	#print(results)
	with open(resultsfile, "w") as file:
		json.dump(results, file, indent=4)
	print(f"output at: {resultsfile}")
