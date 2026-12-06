import os
import sys, json; sys.path.insert(0,'.')
from capture import call, SECRETS
W="https://automationintesting.online"
J={"Content-Type":"application/json","Accept":"application/json"}
call("WEB-11_admin_login_wrong","POST",W+"/ui-api/auth/login",folder="web",headers=J,body={"username":"admin","password":"wrongpass1"})
import requests
r=requests.post(W+"/ui-api/auth/login",headers=J,json={"username":"admin","password":os.environ["RBP_ADMIN_PASSWORD"]},timeout=30)
print("login",r.status_code, r.headers.get('set-cookie','')[:40]); tok=r.json().get("token"); SECRETS.append(tok)
open('../evidence/web/WEB-12_admin_login.txt','w').write(f"# WEB-12 admin login\nPOST {W}/ui-api/auth/login\nContent-Type: application/json\n\n{{\"username\":\"admin\",\"password\":\"***MASKED***\"}}\n\n## RESPONSE\nHTTP {r.status_code}\n{{\"token\":\"***MASKED***\"}}\n")
A={**J,"Cookie":"token="+tok}
call("WEB-13_admin_bookings_room999","GET",W+"/ui-api/booking?roomid=999",folder="web",headers=A,note="admin view of booking made for a room that does not exist")
call("WEB-14_admin_bookings_room1","GET",W+"/ui-api/booking?roomid=1",folder="web",headers=A,note="admin view of room 1 bookings incl. past-dated and depositpaid=true ones")
call("WEB-15_booking_list_no_auth","GET",W+"/ui-api/booking?roomid=1",folder="web",headers=J,note="same list without admin cookie")
call("WEB-16_message_count","GET",W+"/ui-api/message/count",folder="web",headers=A)
open('/workspace/algohire-work/webtok.txt','w').write(tok)
