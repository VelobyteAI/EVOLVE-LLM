VERSION = "4.6.7"

DATE = r"(?:(?:\d\d[2468][048]|\d\d[13579][26]|\d\d0[48]|[02468][048]00|[13579][26]00)-02-29|\d{4}-(?:(?:0[13578]|1[02])-(?:0[1-9]|[12]\d|3[01])|(?:0[469]|11)-(?:0[1-9]|[12]\d|30)|(?:02)-(?:0[1-9]|1\d|2[0-8])))"
BYTE = "25[0-5]|2[0-4][0-9]|1[0-9][0-9]|[1-9][0-9]|[0-9]"
WORD = "[0-9a-fA-F]{1,4}"
ANY_UUID = "[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-%s[0-9a-fA-F]{3}-[89abAB][0-9a-fA-F]{3}-[0-9a-fA-F]{12}"
FRACTIONS = [r"(?:\.\d+)?", "", *(rf"\.\d{{{digits}}}" for digits in range(1, 10))]
ZONES = ["Z", r"Z|([+-](?:[01]\d|2[0-3]):[0-5]\d)"]

PAIRS = {
    ("email", r"^(?:[A-Za-z0-9_'+\-]+\.)*[A-Za-z0-9_'+\-]*[A-Za-z0-9_+-]@(?:[A-Za-z0-9][A-Za-z0-9\-]*\.)+[A-Za-z]{2,}$"),
    ("date", f"^{DATE}$"),
    ("ipv4", rf"^(?:(?:{BYTE})\.){{3}}(?:{BYTE})$"),
    ("ipv6", f"^(({WORD}:){{7}}{WORD}|({WORD}:){{1,7}}:|({WORD}:){{1,6}}:{WORD}|" + "|".join(f"({WORD}:){{1,{7 - most}}}(:{WORD}){{1,{most}}}" for most in range(2, 6)) + f"|{WORD}:((:{WORD}){{1,6}})|:((:{WORD}){{1,7}}|:))$"),
    ("uuid", f"^({ANY_UUID % '[1-8]'}|00000000-0000-0000-0000-000000000000|ffffffff-ffff-ffff-ffff-ffffffffffff)$"),
    *(("uuid", f"^({ANY_UUID % version})$") for version in range(1, 9)),
    *(("date-time", rf"^{DATE}T(?:(?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d{fraction}(?:{zone}))$") for fraction in FRACTIONS for zone in ZONES),
}
