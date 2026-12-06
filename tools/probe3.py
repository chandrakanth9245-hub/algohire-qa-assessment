import sys, json; sys.path.insert(0,'.')
from capture import call, SECRETS
W="https://automationintesting.online"
J={"Content-Type":"application/json","Accept":"application/json"}
def bk(**kw):
    b={"roomid":1,"firstname":"Testy","lastname":"Qaexample","depositpaid":False,"email":"testy.qa@example.com","phone":"01234567890","bookingdates":{"checkin":"2027-08-10","checkout":"2027-08-12"}}
    b.update(kw); return b
call("WEB-01_ui_booking_baseline","POST",W+"/ui-api/booking",folder="web",headers=J,body=bk(),note="same payload shape the reservation page JS builds (depositpaid always false, dates from calendar)")
call("WEB-02_checkout_before_checkin","POST",W+"/ui-api/booking",folder="web",headers=J,body=bk(bookingdates={"checkin":"2027-08-20","checkout":"2027-08-18"}),note="calendar UI cannot produce checkout before checkin")
call("WEB-03_past_dates","POST",W+"/ui-api/booking",folder="web",headers=J,body=bk(bookingdates={"checkin":"2020-01-10","checkout":"2020-01-12"}),note="past stay")
call("WEB-04_depositpaid_true","POST",W+"/ui-api/booking",folder="web",headers=J,body=bk(depositpaid=True,bookingdates={"checkin":"2027-08-24","checkout":"2027-08-26"}),note="UI always sends depositpaid:false; can a guest claim deposit paid?")
call("WEB-05_nonexistent_room","POST",W+"/ui-api/booking",folder="web",headers=J,body=bk(roomid=999,bookingdates={"checkin":"2027-09-01","checkout":"2027-09-03"}),note="roomid that is not listed")
call("WEB-06_overlap_same_dates","POST",W+"/ui-api/booking",folder="web",headers=J,body=bk(),note="exact same room+dates as WEB-01 (double booking)")
call("WEB-07_zero_night","POST",W+"/ui-api/booking",folder="web",headers=J,body=bk(bookingdates={"checkin":"2027-09-10","checkout":"2027-09-10"}),note="checkin == checkout")
call("WEB-08_short_names","POST",W+"/ui-api/booking",folder="web",headers=J,body=bk(firstname="Te",lastname="Qa",bookingdates={"checkin":"2027-09-14","checkout":"2027-09-15"}),note="2-char names - server validation message check")
call("WEB-09_room_list","GET",W+"/ui-api/room",folder="web",headers=J)
call("WEB-10_room1_report","GET",W+"/ui-api/report/room/1",folder="web",headers=J,note="unavailable dates shown in calendar")
