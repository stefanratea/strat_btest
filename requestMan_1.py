#@title Cm_futures functions
import datetime as dt
import pytz
import hmac
import time
import hashlib
import requests
from urllib.parse import urlencode

class RequestManager:
    def __init__(self, key, secret):
        self.KEY = key
        self.SECRET = secret
        self.BASE_URL = 'https://fapi.binance.com'

    def hashing(self, query_string):
        return hmac.new(
            self.SECRET.encode("utf-8"), query_string.encode("utf-8"), hashlib.sha256
        ).hexdigest()


    def get_timestamp(self):
        return int(time.time() * 1000)


    def dispatch_request(self, http_method):
        session = requests.Session()
        session.headers.update(
            {"Content-Type": "application/json;charset=utf-8", "X-MBX-APIKEY": self.KEY}
        )
        return {
            "GET": session.get,
            "DELETE": session.delete,
            "PUT": session.put,
            "POST": session.post,
        }.get(http_method, "GET")


    # used for sending request requires the signature
    def send_signed_request(self, http_method, url_path, payload={}):
        query_string = urlencode(payload)
        # replace single quote to double quote
        query_string = query_string.replace("%27", "%22")
        if query_string:
            query_string = "{}&timestamp={}".format(query_string, self.get_timestamp())
        else:
            query_string = "timestamp={}".format(self.get_timestamp())

        url = (
            self.BASE_URL + url_path + "?" + query_string + "&signature=" + self.hashing(query_string)
        )
        print(dt.datetime.now(pytz.utc), "{} {}".format(http_method, url))
        params = {"url": url, "params": {}}
        response = self.dispatch_request(http_method)(**params)
        return response.json() #, response.headers['x-mbx-used-weight-1m']


    # used for sending public data request
    def send_public_request(self, url_path, payload={}):
        query_string = urlencode(payload, True)
        url = self.BASE_URL + url_path
        if query_string:
            url = url + "?" + query_string
        print(dt.datetime.now(pytz.utc), "{}".format(url))
        response = self.dispatch_request("GET")(url=url)
        return response.json(), response.headers['x-mbx-used-weight-1m']
    
    # used for sending paper trades
    def send_paper_request(self, payload={}):
        r = requests.post("http://127.0.0.1:8884/TRADE", data=payload)
        # print(r.text)
        return r.json()