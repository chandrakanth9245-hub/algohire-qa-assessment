import sys, json; sys.path.insert(0,'.')
from capture import call, SECRETS
B="https://restful-booker.herokuapp.com"
import os; U,P=os.environ["RB_USERNAME"],os.environ["RB_PASSWORD"]; SECRETS.append(P)
J={"Content-Type":"application/json","Accept":"application/json"}
tok=call("API-AUTH-01b_token_for_batch2","POST",B+"/auth",headers=J,body={"username":U,"password":P}).json()["token"]
SECRETS.append(tok)
import os; os.system(f"sed -i 's/{tok}/***MASKED***/g' ../evidence/api/API-AUTH-01b_token_for_batch2.txt")
C={**J,"Cookie":"token="+tok}
base=lambda **kw: {**{"firstname":"Testy","lastname":"QA","totalprice":200,"depositpaid":True,"bookingdates":{"checkin":"2027-02-10","checkout":"2027-02-12"},"additionalneeds":"None"},**kw}
created=[626]
def mk(name, body, note="", h=J, raw=None):
    r=call(name,"POST",B+"/booking",headers=h,body=body,raw=raw,note=note)
    try: created.append(r.json()["bookingid"])
    except Exception: pass
    return r
mk("API-EDGE-01_checkout_before_checkin", base(bookingdates={"checkin":"2027-03-05","checkout":"2027-03-03"}), "checkout earlier than checkin (mirrors SQL booking 3)")
mk("API-EDGE-02_zero_night_stay", base(bookingdates={"checkin":"2027-03-20","checkout":"2027-03-20"}), "checkin == checkout (mirrors SQL booking 4)")
mk("API-EDGE-03_empty_names", base(firstname="",lastname=""), "empty strings for names")
mk("API-EDGE-04_negative_price", base(totalprice=-500), "negative totalprice")
mk("API-EDGE-05_decimal_price", base(totalprice=111.99), "decimal totalprice - doc says Number")
mk("API-EDGE-06_price_as_string", base(totalprice="abc"), "string totalprice")
mk("API-EDGE-07_deposit_as_string", base(depositpaid="yes"), "depositpaid as string")
mk("API-EDGE-08_invalid_calendar_date", base(bookingdates={"checkin":"2027-02-30","checkout":"2027-02-31"}), "impossible dates")
mk("API-EDGE-09_non_date_text", base(bookingdates={"checkin":"notadate","checkout":"alsonot"}), "free text in date fields")
mk("API-EDGE-10_long_firstname", base(firstname="T"*1000), "1000-char firstname")
mk("API-EDGE-11_past_dates", base(bookingdates={"checkin":"2001-01-01","checkout":"2001-01-03"}), "booking in the past")
b=base(); del b["lastname"]
mk("API-NEG-03_missing_lastname", b, "required field lastname missing")
b=base(); del b["bookingdates"]
mk("API-NEG-04_missing_bookingdates", b, "required object bookingdates missing")
mk("API-NEG-05_malformed_json", None, "malformed JSON body", raw='{"firstname":"Testy",')
mk("API-NEG-06_accept_text_plain", base(), "unsupported Accept header", h={"Content-Type":"application/json","Accept":"text/plain"})
mk("API-NEG-07_no_content_type", None, "no Content-Type header", h={"Accept":"application/json"}, raw=json.dumps(base()))
mk("API-EDGE-12_extra_unknown_field", {**base(),"isAdmin":True,"roomid":99}, "unknown fields sent")
call("API-NEG-08_get_nonnumeric_id","GET",B+"/booking/abc",headers=J)
call("API-NEG-09_get_nonexistent","GET",B+"/booking/99999999",headers=J)
call("API-POS-02_get_xml","GET",f"{B}/booking/{created[1]}",headers={"Accept":"application/xml"},note="XML response format")
call("API-NEG-10_put_missing_fields","PUT",f"{B}/booking/{created[1]}",headers=C,body={"firstname":"OnlyName"},note="PUT with partial body (full body required)")
call("API-EDGE-13_patch_bad_dates","PATCH",f"{B}/booking/{created[1]}",headers=C,body={"bookingdates":{"checkin":"2027-09-10","checkout":"2027-09-01"}},note="PATCH makes checkout before checkin")
call("API-NEG-11_patch_nonexistent","PATCH",f"{B}/booking/99999999",headers=C,body={"firstname":"X"},note="valid token, booking does not exist")
call("API-NEG-12_put_nonexistent","PUT",f"{B}/booking/99999999",headers=C,body=base(),note="valid token, booking does not exist")
# filter semantics: unique name + exact checkin date
r=mk("API-DOC-03a_setup_filter_booking", base(firstname="Filtertesty",lastname="Qaexample",bookingdates={"checkin":"2031-05-15","checkout":"2031-05-18"}), "setup for checkin/checkout filter check")
call("API-DOC-03b_filter_checkin_equal","GET",B+"/booking?firstname=Filtertesty&lastname=Qaexample&checkin=2031-05-15",headers=J,note="doc: checkin >= given date, so booking with checkin=2031-05-15 should be returned")
call("API-DOC-03c_filter_checkin_day_before","GET",B+"/booking?firstname=Filtertesty&lastname=Qaexample&checkin=2031-05-14",headers=J,note="control: one day before")
call("API-DOC-03d_filter_checkout_equal","GET",B+"/booking?firstname=Filtertesty&lastname=Qaexample&checkout=2031-05-18",headers=J,note="doc: checkout >= given date")
call("API-DOC-03e_filter_name_only","GET",B+"/booking?firstname=Filtertesty&lastname=Qaexample",headers=J,note="control: name only")
call("API-AUTH-12_get_without_auth","GET",f"{B}/booking/{created[1]}",headers=J,note="read booking (guest PII) with no credentials")
open('/workspace/algohire-work/created.json','w').write(json.dumps(created))
print(created)
