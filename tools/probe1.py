import sys; sys.path.insert(0,'.')
from capture import call, SECRETS
B="https://restful-booker.herokuapp.com"
import os; U,P=os.environ["RB_USERNAME"],os.environ["RB_PASSWORD"]
J={"Content-Type":"application/json","Accept":"application/json"}
r=call("API-AUTH-01_token_valid","POST",B+"/auth",headers=J,body={"username":U,"password":P},note="valid creds (public documented defaults; masked)")
SECRETS.append(P)
tok=r.json()["token"]; SECRETS.append(tok)
call("API-AUTH-02_token_wrong_password","POST",B+"/auth",headers=J,body={"username":U,"password":"wrongpass"})
call("API-AUTH-03_token_empty_body","POST",B+"/auth",headers=J,body={})
basic="Basic "+__import__('base64').b64encode(f"{U}:{P}".encode()).decode(); SECRETS.append(basic.split()[1])
bk={"firstname":"Testy","lastname":"QA","totalprice":111,"depositpaid":True,"bookingdates":{"checkin":"2027-01-10","checkout":"2027-01-12"},"additionalneeds":"Breakfast"}
r=call("API-POS-01_create_booking","POST",B+"/booking",headers=J,body=bk); bid=r.json()["bookingid"]
call("API-AUTH-04_put_no_auth","PUT",f"{B}/booking/{bid}",headers=J,body=bk)
call("API-AUTH-05_put_wrong_token","PUT",f"{B}/booking/{bid}",headers={**J,"Cookie":"token=abc123"},body=bk)
call("API-AUTH-06_patch_cookie_token","PATCH",f"{B}/booking/{bid}",headers={**J,"Cookie":"token="+tok},body={"firstname":"TestyCookie"})
call("API-AUTH-07_patch_basic_auth","PATCH",f"{B}/booking/{bid}",headers={**J,"Authorization":basic},body={"firstname":"TestyBasic"})
call("API-AUTH-08_patch_basic_wrong","PATCH",f"{B}/booking/{bid}",headers={**J,"Authorization":"Basic "+__import__('base64').b64encode(b"admin:nope").decode()},body={"firstname":"X"})
call("API-AUTH-09_token_as_bearer","PATCH",f"{B}/booking/{bid}",headers={**J,"Authorization":"Bearer "+tok},body={"firstname":"X"},note="token sent as Bearer instead of Cookie")
call("API-AUTH-10_token_in_query","PATCH",f"{B}/booking/{bid}?token={tok}",headers=J,body={"firstname":"X"},note="token in query string")
call("API-AUTH-11_post_booking_with_token","POST",B+"/booking",headers={**J,"Cookie":"token=garbage"},body=bk,note="create booking with a garbage cookie - is auth checked on POST?")
call("API-DOC-01_ping","GET",B+"/ping",note="doc says Success 200 OK but example shows 201 Created")
call("API-DOC-02_delete_status","DELETE",f"{B}/booking/{bid}",headers={**J,"Cookie":"token="+tok},note="doc: 201 Created for delete")
call("API-NEG-01_get_deleted","GET",f"{B}/booking/{bid}",headers=J)
call("API-NEG-02_delete_again","DELETE",f"{B}/booking/{bid}",headers={**J,"Cookie":"token="+tok},note="delete already-deleted booking")
open('/workspace/algohire-work/state.txt','w').write(tok)
